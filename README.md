# Zendeus font

A caps display typeface generated in code from the Zendeus wordmark.
Typing `ZENDEUS` reproduces the wordmark, including its connected letters.

![ZENDEUS set in the font](docs/wordmark.png)

![Sample words](docs/words.png)

## Download

- [`dist/Zendeus-Regular.woff2`](dist/Zendeus-Regular.woff2) for the web
- [`dist/Zendeus-Regular.otf`](dist/Zendeus-Regular.otf) for desktop apps

```css
@font-face {
  font-family: "Zendeus";
  src: url("Zendeus-Regular.woff2") format("woff2");
  font-display: swap;
}

h1 {
  font-family: "Zendeus", sans-serif;
}
```

## Connections

Letters connect the way they do in the wordmark. This is on by default.

![Connected pairs](docs/connections.png)

The same pairs with connections off (`font-feature-settings: "calt" 0`):

![The same pairs, not connected](docs/connections-off.png)

- A bar on the baseline runs on into the next one: E, L and Z into E or Z.
- The top of a stem runs on into the next top bar: H, M, N and U into
  B, D, E, F, P or R.
- Two pairs differ: E joins Z along the top, and M joins E along the baseline.

CSS `letter-spacing` breaks the connections, because the connecting bars have
a fixed length.

## Character set

![Character set](docs/charset.png)

Lowercase letters map to the capitals. The accented vowels
À Á Â Ä È É Ê Ë Ì Í Î Ï Ò Ó Ô Ö Ù Ú Û Ü are included.

B, D, E, F, P and R are drawn open, like the D and E of the wordmark.
Stylistic set 1 (`font-feature-settings: "ss01" 1`) swaps in closed ones:

![Closed letters](docs/closed.png)

## Build

The build needs [Nix](https://nixos.org) with flakes.

    nix develop -c python src/build.py   # writes dist/ and preview/index.html
    nix build                            # same fonts, as a Nix package in ./result

Open `preview/index.html` in a browser to try the font.

To render text to a PNG, shaped the way a browser would:

    nix develop -c python src/render.py out.png "HOME MENU" "ZENDEUS"
    nix develop -c python src/render.py out.png --overlay   # font over the wordmark

## Layout

- `src/geom.py`: outline geometry (boolean operations, corner rounding).
- `src/glyphs.py`: every glyph, its spacing, and which letters connect.
- `src/build.py`: font tables, OpenType features, kerning, preview page.
- `src/preview.html`: template for the preview page.
- `reference/wordmark.svg`: the wordmark the measurements come from.

## License

[MIT](LICENSE)
