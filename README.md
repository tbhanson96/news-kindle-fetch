# News Kindle Fetcher
Docker image for fetching the latest news articles and either storing them in the Newspapers library or sending them directly to Kindle.

## Usage
Each run must specify a delivery method (`api` or `email`) and one or more publications (`nytimes`, `economist`, or `atlantic`). API delivery uploads the generated EPUB to the Newspapers library without emailing it to Kindle. `HOMESERVER_API_KEY` is required for API delivery.

```bash
docker run --rm -it \
  -e HOMESERVER_API_KEY=key \
  -v "$(pwd)/out:/opt/app/out" \
  news-kindle-fetch:latest --delivery api nytimes
```

By default, uploads are sent to `https://files.timbhanson.com/api/ebooks/newspapers`. Override the endpoint when testing against another server:

```bash
docker run --rm -it \
  -e HOMESERVER_API_KEY=key \
  -e NEWSPAPER_UPLOAD_URL=http://host.docker.internal:3000/api/ebooks/newspapers \
  -v "$(pwd)/out:/opt/app/out" \
  news-kindle-fetch:latest --delivery api nytimes
```

Pass multiple publication names to generate and deliver more than one EPUB in a run:

```bash
docker run --rm -it \
  -e HOMESERVER_API_KEY=key \
  -v "$(pwd)/out:/opt/app/out" \
  news-kindle-fetch:latest --delivery api nytimes economist atlantic
```

## Delivery Methods

The application supports `--delivery api` and `--delivery email`, passed through the production npm script along with a required publication:

```bash
npm run start:prod -- --delivery api economist
npm run start:prod -- --delivery api atlantic
npm run start:prod -- --delivery email economist
npm run docker:start -- --delivery api nytimes
```

The Docker image forwards all caller-provided application options through the final line of the `Dockerfile`:

```dockerfile
ENTRYPOINT ["npm", "run", "start:prod", "--"]
```

Everything appended to `docker run` is forwarded by npm to the application. Neither delivery nor publication is defaulted by the image. Direct email delivery uses the retained OAuth environment variables:

```bash
docker run --rm -it \
  -e OAUTH_ID=id \
  -e OAUTH_SECRET=secret \
  -e OAUTH_REFRESH_TOKEN=token \
  -v "$(pwd)/out:/opt/app/out" \
  news-kindle-fetch:latest --delivery email economist
```

## Environment

The Dockerfile declares placeholders for both delivery methods. Provide real credential values at runtime with `-e`; do not bake secrets into the image.

| Variable | Required | Purpose |
| --- | --- | --- |
| `HOMESERVER_API_KEY` | API delivery | API key sent as the `x-api-key` header when uploading an EPUB. |
| `NEWSPAPER_UPLOAD_URL` | No | Newspaper upload endpoint for API delivery. Defaults to `https://files.timbhanson.com/api/ebooks/newspapers`. |
| `OAUTH_ID` | Email delivery | Gmail OAuth client ID used for direct email delivery. |
| `OAUTH_SECRET` | Email delivery | Gmail OAuth client secret used for direct email delivery. |
| `OAUTH_REFRESH_TOKEN` | Email delivery | Gmail OAuth refresh token used for direct email delivery. |

## Atlantic recipe and runtime

`atlantic.recipe` is the official **magazine** recipe (`web_version = False`),
including its optional `date` edition selector. It is copied unchanged from
[`recipes/atlantic.recipe`](https://github.com/kovidgoyal/calibre/blob/182586798c383ce136c17a499a79c883e7e0ce04/recipes/atlantic.recipe)
at upstream master `182586798c383ce136c17a499a79c883e7e0ce04`.
The last commit modifying this recipe is
`9986d6ea35546b55d09051ec967544e0df84ceb3` (2026-10-28).

The pinned Calibre 9.20.0 base supplies `calibre.web.automate.bot_check` and
Camoufox support; the previous deployed 9.12.0 image cannot run this recipe.
The image preinstalls Camoufox and Browserforge data under `/opt/calibre-data`,
outside the base image's ephemeral `/config` volume. Calibre can update these
dependencies on use; outbound access to their download hosts is required. No separate Playwright/pip installation is
needed. Atlantic conversion errors stop delivery rather than uploading a stale
or missing file. Atlantic requests EPUB 3 so retained HTML5 article markup is valid,
then repairs Calibre's empty final next-article link with a local packaging helper.
The upstream recipe remains unchanged. Atlantic uses a process exit status check because Camoufox
writes nonfatal diagnostics to stderr, which `node-calibre` treats as failure.

The existing API delivery endpoint and runtime environment file remain in use.
No Atlantic subscription login or cookie was configured in the original job;
updating this recipe does not establish a subscription session. Do not put
subscription secrets in a recipe, image, command line, or build log.

To repeat conversion and local EPUB checks without sending email or uploading:

```bash
npm run build:prod
podman build -t localhost/news-kindle-fetch:check .
mkdir -p out
podman run --rm -v "$PWD/out:/opt/app/out" --entrypoint ebook-convert \
  localhost/news-kindle-fetch:check atlantic.recipe out/atlantic.epub --epub-version 3
python3 scripts/normalize-atlantic-epub.py out/atlantic.epub
python3 scripts/validate-epub.py out/atlantic.epub
```

The validator checks ZIP integrity, EPUB mimetype placement, XML, manifest and
spine references, and substantive article text. It is not a full EPUBCheck
conformance test or proof of subscription authorization; check those separately.
