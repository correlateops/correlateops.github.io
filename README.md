# CorrelateOps documentation

The static website for [CorrelateOps for Laravel PHP](https://github.com/correlateops/laravel-php) and [CorrelateOps for Laravel Go](https://github.com/correlateops/laravel-go).

- [Laravel PHP quick start](https://correlateops.github.io/php.html)
- [Laravel Go quick start](https://correlateops.github.io/go.html)

## Preview

The complete site is in `docs/`. Open `docs/index.html` in a browser, or start a local preview from this repository's root.

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open [localhost:8080](http://127.0.0.1:8080/). Use the PHP and Go selector to change installation commands and guides. Press `/` in a guide to search that edition. The examples and dashboard screenshots use synthetic data.

## Edit and rebuild

Edit the landing page, templates, FAQ, scripts and styles in `src/`. Keep generated pages under `docs/` in sync. The builder reads the public release commits pinned in `build.py` from local Git checkouts of the two distribution repositories. It does not import host applications, build packages or read working tree changes.

Use Python 3.10 or later. Rendering uses markdown-it-py. The static server and link checks only need the Python standard library. The browser does all search locally.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
git clone https://github.com/correlateops/laravel-php.git output/source/php
git clone https://github.com/correlateops/laravel-go.git output/source/go
.venv/bin/python build.py --php output/source/php --go output/source/go
python3 check.py
```

If you already have both public repositories, pass their paths to `build.py`. Use a recent Git client supporting SHA-256 repositories. For a release update, fetch the new public tags in each checkout. Verify each tag and record its full commit ID and version in `EDITIONS`. Review the landing page, FAQ, package commands, drivers and chapter boundaries against the new guides. Check for retired pages and remove them only after reviewing their replacements. Review the generated diff, including screenshots and licenses.

## Check the website

`python3 check.py` verifies local links, headings, assets and search destinations. It flags unexpected files in `docs/`. Keep workspace samples, logs and preview screenshots in the ignored `output/` directory.

For the optional browser checks, make Playwright available to Node and install Chromium. Set `CHROMIUM_PATH` when using a separate Chromium executable.

```sh
node tests/browser.cjs
```

The check runs a temporary server on the loopback interface and closes it when finished. It blocks third-party requests. Review the screenshots under `output/playwright/`.

## GitHub Pages

In **Settings → Pages**, choose **Deploy from a branch**, select `main` and the `/docs` folder, and save. The site uses relative links and ships prebuilt HTML, CSS, JavaScript and images. No deployment secrets, environment file, paid server or application database are required.

The PHP and Go guides originate in the corresponding public package releases. See each package's [PHP license](https://github.com/correlateops/laravel-php/blob/main/LICENSE) and [Go license](https://github.com/correlateops/laravel-go/blob/main/LICENSE).
