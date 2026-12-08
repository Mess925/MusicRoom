# Architecture: stay inside the diagram, and keep the diagram current

The architecture is drawn in `docs/architecture.excalidraw`. It is the source of truth for which parts exist and who talks to whom. Read it before any change that adds a part, a connection, a route, or a table.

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
   - add, remove, or rename an API route or WebSocket message (update `rest-api-text`, `planned-api-text`, or `websocket-text`);
   - add, remove, or rename a table (update `postgres-text`);
   - build something that was planned (switch its box and arrows from `"strokeStyle": "dashed"` to `"solid"`, and remove "(planned)" or "Planned:" from its text);
   - make an architecture change the user approved under rule 1.

   *Why:* a diagram that's out of date is worse than none, because people trust it.

3. **Keep the drawing's conventions:**
   - Solid outline means it exists in the code; dashed means planned.
   - Every element has a readable `id` (`rest-api`, `postgres`, `arrow-server-redis`). A box's text is `<box id>-text`, and both share the `groupIds` entry `<box id>-group`.
   - In a text element, change `text` and `originalText` together. Add 20 to `height` for each line you add, and make the box at least `14 + 20 × lines + 14` tall.
   - Arrows are not attached to boxes. If you move or resize a box, move its arrows (`x`, `y`, `points`) as well.
   - The file must stay valid JSON, and all `id`s must be unique.

4. **Check the drawing after editing it.** Open the file on excalidraw.com (menu → Open), or ask the user to, and make sure no text runs past its box.
   *Why:* the JSON can be valid while the picture is broken.
