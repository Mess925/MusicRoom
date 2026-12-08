# Music Room architecture

Solid outline or line = in the code today. Dashed = planned.

```mermaid
flowchart LR
    subgraph ios-app["iOS app (SwiftUI + SwiftData)"]
        ios-screens["<b>Screens</b><br/>Sign in, sign up, onboarding<br/>Create or join a room<br/>Live queue, add track, vote (planned)"]
        ios-music-sdk["<b>Music SDK wrapper</b><br/>Playback (room owner's device)<br/>Catalog search"]
    end

    subgraph server["Python server (FastAPI)"]
        rest-api["<b>REST API</b><br/>POST /auth/signup, signin,<br/>refresh, signout<br/>GET, PATCH /users/me<br/>POST /rooms/public<br/>POST /rooms/private -> access code<br/>POST /rooms/{id}/join<br/>DELETE /rooms/{id} (owner only)<br/>GET /health (Postgres + Redis)"]
        websocket["<b>WebSocket</b><br/>One channel per room"]
        planned-api["<b>More API</b><br/>Room members, friends<br/>Add / remove tracks, votes<br/>Playback state"]
        queue-logic["<b>Queue logic</b><br/>Order by votes, then time added<br/>Playing track stays fixed"]
    end

    postgres[("<b>PostgreSQL 17 (Alembic)</b><br/>rooms: id, owner_id, name,<br/>visibility, access_code, created_at<br/>users: id, email, hashed_password,<br/>display_name, avatar, created_at<br/>refresh_tokens: id, user_id,<br/>token_hash, expires_at, used_at,<br/>created_at<br/>Planned: room_members,<br/>tracks, room_tracks, votes<br/>(one vote per user per track)")]
    redis["<b>Redis</b><br/>Connection pool, health check PING<br/>Sign in rate limiting<br/>Planned: pub/sub so every<br/>worker sees room events"]
    music-provider["<b>Music provider</b><br/>Track catalog<br/>Audio streaming"]

    ios-app -->|"REST: auth, profile, rooms (more planned)"| server
    server -.->|"WebSocket: live queue"| ios-app
    ios-app <-.->|"Search and audio"| music-provider
    server -.->|"Verify track ID"| music-provider
    server <-->|"async SQLAlchemy"| postgres
    server <-->|"asyncio"| redis

    classDef client fill:#a5d8ff,stroke:#1e1e1e,color:#1e1e1e
    classDef api fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef db fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
    classDef cache fill:#d0bfff,stroke:#1e1e1e,color:#1e1e1e
    classDef external fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e
    classDef planned stroke-dasharray:6 4

    class ios-screens,ios-music-sdk client
    class rest-api,websocket,planned-api,queue-logic api
    class postgres db
    class redis cache
    class music-provider external
    class ios-music-sdk,websocket,planned-api,queue-logic planned
```
