# saffetsiraz.github.io

The Lucuxis website: <https://saffetsiraz.github.io/> (English) and <https://saffetsiraz.github.io/tr/> (Turkish).
GitHub Pages builds it with Jekyll from the `main` branch. `app-ads.txt`, `google9e47a646460da0c1.html` and the
privacy and terms pages must keep their paths: the stores and ad networks link to them.

## How the site is put together

- `_data/games.yml`: every game with its English and Turkish texts. The home page, the game pages, the menus and the
  footer are built from this list.
- `_data/i18n.yml`: interface text in both languages.
- `_layouts/`: `default` (page frame), `home`, `game` and `policy`.
- `_includes/`: header, footer, cards, store buttons, icons and the SEO tags.
- `assets/site.css` and `assets/site.js`: the design and its small scripts.
- `assets/img/games/<id>/`: store art for each game. `assets/img/brand/`: logo, icons and the social preview image.
- `<id>/index.html` and `tr/<id>/index.html`: three-line pages, one per game and language. They are all identical;
  the game is found from the folder name.
- `<id>/privacypolicy.md` and `<id>/termsofservice.md`: the policy pages (English only), linked from Google Play.

## Adding a game

1. Get the images. From the repository root, with Python 3.11+ and Pillow:

   ```
   python -P _tools/fetch_store_assets.py steam <steam app id> <id>
   python -P _tools/fetch_store_assets.py play <android package> <id>
   ```

   `<id>` is the folder name, for example `nohesitation`. The script also prints the store's English and Turkish
   short descriptions.
2. Add the game to `_data/games.yml`. The fields are described at the top of the file.
3. Copy `nohesitation/index.html` to `<id>/index.html` and to `tr/<id>/index.html`.
4. For a mobile game, add `<id>/privacypolicy.md` and `<id>/termsofservice.md` (copy another game's and change
   `title`, `game` and `permalink`), set `policies: true`, and add its ad sellers to `app-ads.txt` if they are new.

To make another PC game the big one on the home page, move `featured: true` to it and update `hero.play` in
`_data/i18n.yml`.

## Previewing a change

Push the change to any branch other than `main`. The "Preview build" workflow builds the site with GitHub Pages' own
builder, checks the important files and uploads the result:

```
gh run watch
gh run download --name site --dir _preview
python -m http.server 8000 --directory _preview
```

Then open <http://localhost:8000>. Merging into `main` publishes the site.
