# Architecture: stay inside the diagram, and keep the diagram current

The architecture is drawn in `docs/architecture.md`. It is the source of truth for which parts exist and who talks to whom. Read it before any change that adds a part, a connection, a route, or a table.

## The architecture in short

- The iOS app talks only to the Python server: REST for actions, a WebSocket for live room updates.
- The iOS app talks to the music provider directly for catalog search and audio. Audio never passes through our server.
- The server is the only thing that talks to PostgreSQL and Redis. Clients never reach either one.
- Redis sits beside the server, not between the app and the server. It is for server-side jobs: pub/sub between workers, rate limiting, and later caching.
- The server checks track IDs with the music provider.

## Rules

1. **Ask the user before changing the architecture.** Stop and ask in chat before a change that:
   - adds or removes a part (a new service, datastore, queue, or third-party API);
   - adds or changes a connection (for example, the app calling something other than our server, a client reaching Postgres or Redis, or audio going through the server);
   - moves a responsibility to another part (for example, queue ordering moving from the server to the app).

   Say what would change and why, and wait for a yes. Building something the diagram already shows as planned (dashed) does not need asking.
   *Why:* the architecture changes only when someone decides it should; an agent finishing a task shouldn't change it on the side.

2. **Update the diagram in the same change** whenever you:
   - add, remove, or rename an API route or WebSocket message (update the `rest-api`, `planned-api`, or `websocket` node);
   - add, remove, or rename a table (update the `postgres` node);
   - build something that was planned (remove its node from the `planned` class, change its arrows from `-.->` to `-->`, and remove "(planned)" or "Planned:" from its text);
   - make an architecture change the user approved under rule 1.

   *Why:* a diagram that's out of date is worse than none, because people trust it.

3. **Keep the drawing's conventions:**
   - The diagram is one Mermaid `flowchart` block, so GitHub can preview it.
   - Solid means it exists in the code; dashed means planned (the `planned` class for nodes, `-.->` for arrows).
   - Every node and subgraph has a readable, unique `id` (`rest-api`, `postgres`, `redis`).

4. **Check the drawing after editing it.** Preview `docs/architecture.md` on GitHub or in a Mermaid viewer, or ask the user to, and make sure it renders.
   *Why:* one syntax error stops the whole diagram from showing.
