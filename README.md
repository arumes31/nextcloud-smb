<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
    <img src=".github/assets/banner-light.svg" width="100%" alt="Nextcloud SMB: A Nextcloud Apache image with SMB external storage support.">
  </picture>
</p>

<p align="center"><strong>A Nextcloud Apache image with SMB external storage support.</strong></p>

# Nextcloud SMB

A hardened Nextcloud Apache image with the PHP `smbclient`
extension and Samba client installed for external SMB storage.

Both build stages use the moving `nextcloud:production` tag. CI resolves it to
one digest for both stages and the upstream vulnerability comparison. CI and the
daily publisher pull the current base image on every build.

## Features

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/features-dark.svg">
  <img src=".github/assets/features-light.svg" width="100%" alt="Nextcloud Apache, SMB expansion, Unprivileged runtime, Published images, Optional Redis, Two architectures">
</picture>


## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/how-it-works-dark.svg">
  <img src=".github/assets/how-it-works-light.svg" width="100%" alt="Pull the published image; Configure Nextcloud; Connect SMB storage">
</picture>


## Quick start: Docker Compose (GHCR)

Use Docker Engine with Compose v2. Save this as `compose.yaml`:

```yaml
services:
  nextcloud:
    image: ghcr.io/arumes31/nextcloud-smb:production-smb
    ports:
      - "127.0.0.1:8080:8080" # Keep the first-run installer off the LAN.
    volumes:
      - nextcloud:/var/www/html # Persist application configuration and data.
    restart: unless-stopped

volumes:
  nextcloud:
```

```bash
docker compose pull
docker compose up -d
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080) on the Docker host. Complete
the [Nextcloud installation wizard](https://docs.nextcloud.com/server/latest/admin_manual/installation/installation_wizard.html)
with your intended database. This minimal example does not provision a
database or a TLS reverse proxy. Configure HTTPS before exposing it beyond
the host. Then enable Nextcloud's External storage support app and configure
your [SMB external storage](https://docs.nextcloud.com/server/latest/admin_manual/configuration_files/external_storage/smb.html).

Use `docker compose ps` to check the container health, and
`docker compose logs nextcloud` if setup stops before the login page.

Both `linux/amd64` and `linux/arm64` are published.

| Image reference | Intended use |
| --- | --- |
| `ghcr.io/arumes31/nextcloud-smb:production-smb` | Moving production image, following upstream Nextcloud production. |
| A published commit tag or `@sha256:…` digest | Reproduce an inspected image for a deliberate deployment or rollback. |

Back up the Nextcloud volume and its database before updating. For an
existing Compose deployment use `docker compose pull` then
`docker compose up -d`; keep the original persistent volume and database.
Use a digest you have verified when a deployment must not change
automatically.

## Docker run alternative

```console
docker run --pull always --name nextcloud-smb --publish 127.0.0.1:8080:8080 \
  --volume nextcloud:/var/www/html \
  ghcr.io/arumes31/nextcloud-smb:production-smb
```

The image listens on port 8080 and runs as `www-data` (UID/GID 33). When using
a bind mount, make the target writable by UID 33. The standard Nextcloud image
environment variables and volumes remain supported.

When `REDIS_HOST` is set, the upstream entrypoint configures Redis sessions in a
pre-created `redis-session.ini` owned by UID 33 with mode `0600`. The PHP
configuration directory remains root-owned; only this session file is writable
by the runtime user.

## Configuration

| Setting | Default in the example | Notes |
| --- | --- | --- |
| HTTP port | `127.0.0.1:8080` | The container listens on port 8080. Publish externally only with appropriate TLS and access controls. |
| Persistent data | `nextcloud:/var/www/html` | A bind-mounted directory must be writable by UID 33. |
| `REDIS_HOST` | Unset | Optional Redis sessions; use your existing Redis service. |

## Build

```console
docker build --pull --tag nextcloud-smb:local .
```

Use `--pull` when rebuilding locally to pick up the current `nextcloud:production`
image instead of reusing a cached base image.

## Security and maintenance

- The default Nextcloud base tracks the moving `nextcloud:production` tag.
- Debian packages are not pinned: the build runs `apt-get upgrade`, so Debian
  security fixes ship even before upstream rebuilds its image. CI and publishing
  pass a fresh `APT_REFRESH` build argument so the cached upgrade layer is never
  reused; locally add `--build-arg APT_REFRESH="$(date +%s)"` (or `--no-cache`). The PECL
  extension release, actions, and scanners remain version or digest pinned.
- CI verifies the extension, CLI, non-root runtime, startup with and without
  Redis session configuration, health endpoint, and bounded failure behavior
  before scanning the resulting image for high/critical issues.
- Any fixable high/critical CVE in an OS package fails CI, including ones
  inherited from upstream. Other CVEs inherited from the exact upstream image
  (for example in Nextcloud's signed core) are reported in the CI summary and
  allowed. Fixable high/critical CVEs added by this image fail CI. Matching includes the package version and
  library location; high/critical secret findings and scanner errors also fail.
- The daily publisher emits amd64/arm64 images, SBOM and provenance attestations.
- Publishing runs on every push to `main` (except documentation-only changes:
  Markdown, `LICENSE`, `.github/CODEOWNERS`), daily, and manually through the
  `Publish image` workflow. To publish the current `main` manually:

  ```console
  gh workflow run publish.yml --repo arumes31/nextcloud-smb --ref main
  ```

- A separate keepalive job on scheduled and manual publishing runs re-enables
  both scheduled workflows through the GitHub API, even if the image build fails.
  This is a workaround for GitHub's inactivity timeout; if publishing is already
  disabled, enable the workflow manually first.
- Dependabot proposes Docker and GitHub Actions updates. Keep the Nextcloud base
  on `production`; review updates to the remaining pinned dependencies promptly.

See [SECURITY.md](SECURITY.md) to report vulnerabilities.

## License

MIT
