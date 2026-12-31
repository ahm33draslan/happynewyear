# سنة سعيدة يا عهد

A New Year's present page for Ahd, live on GitHub Pages.

## Adding photos and memories

Everything personal is in one block at the top of the `<script>` in `index.html` (search for `EDIT HERE`):

- `HERO_PHOTO`: the big photo at the top, e.g. `"assets/photos/us.jpg"`
- `MEMORIES`: one `{ when, title, text, photo }` per memory, in order (`photo` is optional)
- `PHOTOS`: one `{ src, caption }` per gallery photo
- `WISHES`: the three wishes inside the ornaments
- `SONG`: put an mp3 at `assets/song.mp3` and the play button appears by itself

Put the image files in `assets/photos/`. While a list is empty, the page shows gentle placeholders.

To see the midnight celebration early, open the page with `?preview=midnight` at the end of the link.
