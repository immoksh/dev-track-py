# Screenshots to capture

The main README embeds two images from this folder. Save your Postman captures
here with these exact filenames:

| Filename                    | What to capture                                                        |
| --------------------------- | ---------------------------------------------------------------------- |
| `post-issue-success.png`    | `POST /api/issues/` with the critical-priority body — showing **201 Created** and the `message` field in the response |
| `post-issue-failure.png`    | `POST /api/issues/` with `"title": ""` — showing **400 Bad Request** and `{"error": "Title cannot be empty"}` |

Both requests are pre-built in `postman/DevTrack.postman_collection.json`
("Create Issue - critical (201)" in the Issues folder, and
"FAIL Create Issue - empty title (400)").

Make sure the status code and the response body are both visible in the frame.
