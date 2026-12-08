# Music Room workflows

How code gets from a pull request to production. The files are in `.github/workflows/`.

Solid outline or line = in the code today. Dashed = planned. Blue = a person, green = a
GitHub Actions job, purple = a `make` command (run from `MusicRoomBackend/`), yellow =
something stored, red = an outside service.

Backend deployment also needs the one-time setup in
[`MusicRoomBackend/README.md`](../MusicRoomBackend/README.md#one-time-setup).

## From pull request to production

```mermaid
flowchart LR
    subgraph to-dev["Into dev"]
        feature-pr["<b>Pull request into dev</b><br/>Optional label:<br/>Build & Push Image"]
        build-image["<b>Build and push image</b><br/>Only for labelled pull requests"]
        testflight["<b>iOS TestFlight</b><br/>Only for iOS app changes"]
    end

    subgraph to-main["dev to main"]
        nightly["<b>Nightly release</b><br/>08:00 Singapore<br/>Tests, then fast-forward"]
        sync-main["<b>make sync-main</b><br/>By hand, no tests"]
    end

    subgraph release["Release"]
        prepare-release["<b>make prepare-release</b><br/>Empty commit + changelog"]
        release-pr["<b>RELEASE: pull request</b><br/>Review, label ready for release,<br/>merge commit"]
        deploy["<b>Deploy backend</b><br/>Deploys the latest image"]
    end

    registry[("<b>Artifact Registry</b><br/>musicroom-api:YYYYMMDD-NN")]
    cloud-run["<b>Cloud Run</b><br/>musicroom-api"]
    app-testers["<b>TestFlight</b><br/>Internal testers"]

    feature-pr -->|"merge"| build-image
    feature-pr -->|"merge"| testflight
    testflight --> app-testers
    build-image -->|"push"| registry
    to-dev -->|"later: dev moves to main"| to-main
    to-main --> prepare-release
    prepare-release --> release-pr
    release-pr -->|"merge into main"| deploy
    registry -->|"latest image"| deploy
    deploy --> cloud-run

    classDef person fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef job fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef store fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
    classDef command fill:#d0bfff,stroke:#1e1e1e,color:#1e1e1e
    classDef external fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e

    class feature-pr,release-pr person
    class build-image,testflight,nightly,deploy job
    class registry store
    class sync-main,prepare-release command
    class cloud-run,app-testers external
```

## Nightly release (`nightly-release.yml`)

Only syncs `dev` into `main`. It deploys nothing.

```mermaid
flowchart LR
    nightly-trigger["<b>00:00 UTC or by hand</b>"]
    nightly-repair["<b>repair</b><br/>Bring commits that are only<br/>on main back into dev"]
    nightly-resolve["<b>resolve</b><br/>Pin the latest dev commit"]
    nightly-skip["<b>Stop</b><br/>Nothing new"]
    nightly-backend["<b>backend</b><br/>Lint, unit, integration"]
    nightly-ios["<b>ios</b><br/>Build + unit tests<br/>on a simulator"]
    nightly-merge["<b>merge</b><br/>Fast-forward main<br/>to that commit"]
    nightly-alert["<b>alert</b><br/>On any failure: open or update<br/>an issue, mention contributors"]
    nightly-clear["<b>all-clear</b><br/>Close the failure issue"]
    nightly-main[("<b>main</b>")]

    nightly-trigger --> nightly-repair
    nightly-repair --> nightly-resolve
    nightly-repair -->|"conflict"| nightly-alert
    nightly-resolve -->|"main = dev, nothing repaired"| nightly-skip
    nightly-resolve --> nightly-backend
    nightly-resolve --> nightly-ios
    nightly-backend -->|"pass"| nightly-merge
    nightly-ios -->|"pass"| nightly-merge
    nightly-merge --> nightly-main
    nightly-merge -->|"pass"| nightly-clear
    nightly-backend -->|"fail"| nightly-alert
    nightly-ios -->|"fail"| nightly-alert
    nightly-merge -->|"fail"| nightly-alert

    classDef person fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef job fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef store fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e

    class nightly-trigger person
    class nightly-repair,nightly-skip,nightly-resolve,nightly-backend,nightly-ios,nightly-merge,nightly-alert,nightly-clear job
    class nightly-main store
```

## Build and push image (`build-image.yml`)

```mermaid
flowchart LR
    image-merge["<b>Push to dev</b>"]
    image-plan["<b>plan</b><br/>Merged pull request labelled<br/>Build & Push Image?"]
    image-skip["<b>Stop</b><br/>No image"]
    image-test["<b>test</b><br/>Backend tests"]
    image-build["<b>build</b><br/>make image-build image-push"]
    image-registry[("<b>Artifact Registry</b><br/>musicroom-api:YYYYMMDD-NN<br/>Keeps the 5 newest")]
    image-tag[("<b>Git tag</b><br/>image-YYYYMMDD-NN<br/>on the built commit")]

    image-merge --> image-plan
    image-plan -->|"no"| image-skip
    image-plan -->|"yes"| image-test
    image-test -->|"pass"| image-build
    image-build --> image-registry
    image-build --> image-tag

    classDef person fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef job fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef store fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e

    class image-merge person
    class image-plan,image-skip,image-test,image-build job
    class image-registry,image-tag store
```

## Deploy backend (`deploy-backend.yml`)

Nothing is built here. It stops if there is no image, or if the latest image's commit is
not on `main`.

```mermaid
flowchart LR
    deploy-trigger["<b>Push to main</b><br/>or Run workflow"]
    deploy-plan["<b>plan</b><br/>Merged RELEASE: pull request<br/>labelled ready for release?<br/>Retries after a release merge<br/>(Run workflow skips this)"]
    deploy-fail["<b>Fail</b><br/>Release merge, but no<br/>matching pull request"]
    deploy-skip["<b>Stop</b><br/>Not a release"]

    subgraph deploy-job["deploy"]
        deploy-pick["<b>Pick the latest image</b><br/>Its commit must be on main"]
        deploy-migrate["<b>Migrate</b><br/>alembic upgrade head<br/>(job musicroom-migrate)"]
        deploy-release["<b>Deploy</b><br/>musicroom-api"]
        deploy-tag["<b>Tag the release</b><br/>backend-YYYYMMDD-NN"]
    end

    deploy-sync["<b>sync-dev</b><br/>Bring main back into dev"]
    deploy-image-tags[("<b>Git tags</b><br/>image-YYYYMMDD-NN")]
    deploy-cloud-run["<b>Cloud Run</b>"]

    deploy-trigger --> deploy-plan
    deploy-plan -->|"no"| deploy-skip
    deploy-plan -->|"release not found"| deploy-fail
    deploy-plan -->|"yes"| deploy-pick
    deploy-plan -->|"yes"| deploy-sync
    deploy-image-tags --> deploy-pick
    deploy-pick --> deploy-migrate
    deploy-migrate --> deploy-release
    deploy-release --> deploy-cloud-run
    deploy-release --> deploy-tag

    classDef person fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef job fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef store fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
    classDef external fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e

    class deploy-trigger person
    class deploy-plan,deploy-skip,deploy-fail,deploy-pick,deploy-migrate,deploy-release,deploy-tag,deploy-sync job
    class deploy-image-tags store
    class deploy-cloud-run external
```

## Release commands

```mermaid
flowchart LR
    subgraph prepare["make prepare-release"]
        prepare-check["<b>Check the latest image</b><br/>Its commit must be on main"]
        prepare-log["<b>Write the changelog</b><br/>Last backend- tag<br/>to the image's commit"]
        prepare-pr["<b>Open or refresh</b><br/>RELEASE: pull request<br/>with one empty commit"]
    end

    subgraph sync["make sync-main"]
        sync-compare["<b>Compare</b><br/>origin/main and origin/dev"]
        sync-repair["<b>If they have split</b><br/>Merge main back into dev<br/>(stops on conflicts)"]
        sync-push["<b>Ask, then push</b><br/>Fast-forward only"]
    end

    sync-compare --> sync-repair
    sync-repair --> sync-push
    sync-compare -->|"not split"| sync-push
    sync-push -->|"then"| prepare-check
    prepare-check --> prepare-log
    prepare-log --> prepare-pr

    classDef command fill:#d0bfff,stroke:#1e1e1e,color:#1e1e1e

    class prepare-check,prepare-log,prepare-pr,sync-compare,sync-repair,sync-push command
```

## Backend tests (`backend-tests.yml`) and iOS TestFlight (`ios-testflight.yml`)

```mermaid
flowchart LR
    tests-trigger["<b>Backend changes</b><br/>Pull request, or push to main"]
    tests-call["<b>Called by</b><br/>Nightly release,<br/>Build and push image"]

    subgraph tests["Backend tests"]
        tests-lint["<b>lint</b><br/>ruff check + format"]
        tests-unit["<b>unit</b><br/>With coverage"]
        tests-integration["<b>integration</b><br/>Postgres 17 + Redis 8"]
    end

    flight-trigger["<b>iOS changes</b><br/>Push to dev, or by hand"]
    flight-build["<b>testflight</b><br/>Archive, sign, upload"]
    flight-testers["<b>TestFlight</b><br/>Internal testers"]

    tests-trigger --> tests
    tests-call --> tests
    flight-trigger --> flight-build
    flight-build --> flight-testers

    classDef person fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef job fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef external fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e

    class tests-trigger,flight-trigger person
    class tests-call,tests-lint,tests-unit,tests-integration,flight-build job
    class flight-testers external
```
