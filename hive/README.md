# Hive

## Problems, Questions, Ideas and Suggestions

Feel free to open a discussion in your own repository for any idea or suggestion you might have!

Please do try to stick to describing the problem you face - this will make it easier to have a thoughtful dialog on the best solution.

Please do not open issues directly.

## Contributing

Hive is built for all of us, so contributing back is much appreciated!

If you bump into any problems or have any suggestions, please open an issue. It only takes a minute and helps focus development.

If you have time to develop yourself, first of all, thanks!

There's a few things that'll help you along the way.

1. Read the docs, and feel free to ask questions!
1. Open an issue or assign an existing issue to yourself before starting to work, so we can discuss the design of the feature you want to work on.
1. Create a sensibly-named feature branch for your work. Call it feature/{feature*name}. Alternatively, create a branch for an issue from the UI. Please do not create branches for specific organizations or groups*.
1. Make sure you're writing in the right repo - some [Hive-related features are not meant for hive.](#faq-should-hive-do-x).
1. Think about writing code that will be clear and easy to edit by unexperienced future devs. Remember that most people coding here are not full stack developers, and we don't want the system to become spaghetti Hive4

## Documentation

Hive's setup instructions are detailed in this page.  
Everything else can be found in the documentation tab once hive is started, and some documentation is also accessible as interactive tutorial via the support (life saver wheel) icon throughout the system.

If you really want to, you can also find the Markdown source of the docs under the `docs/` folder.

## Releasing

You've merged plenty of PRs and want to release a new version? Great! Before bumping the version, you need to decide what type of upgrade it will be.

The basis is `semver`, with the "external API" we might break being the frontend and behaviours of objects in the system (like queues).

- `patch` - Without any changes that affect the external API.
- `minor` - A change to the external API that adds behaviour in a backward-compatible way.
- `major` - A change to the external API that adds behaviour in a **non** backward-compatible way.

Now that you've decided what type of bump you'll do, here are the steps you need to follow:

1. `git checkout main`
1. `git pull` -- make sure you are up to date!
1. `cd core`
1. `uv run bump-my-version bump <bump_type>` -- bump_type is `patch`, `minor`, or `major`. This creates a commit + a tag!
1. `git push origin main --tags` -- push both the commit and the new tag!
1. Using your Git host's UI, create the new release (don't mark it as latest until the CI finishes)
1. Once the CI finished, mark it as latest.

That's it! Enjoy your new release!

## Installation

### Dependencies

To install Hive, first setup the dependencies as follows.

- Python (see `core/pyproject.toml` for version)
- [Docker](https://docs.docker.com/get-started/get-docker/)
- Git (Bash CLI)
- Hive's code and the latest base images and dependencies files from your release artifacts (see [`DEPLOYMENT.md`](../DEPLOYMENT.md) for how to prepare these for an offline/air-gapped target).

### Production Mode

#### Code

- To get a copy of the code, clone or download this repository (or its release archive) directly.

#### SSL

SSL must be set up. There are sample keys in /ssl, the path to it can be configured as an environmental variable, `HIVE_SSL_PATH`.

#### Base Images

Hive uses [Docker](https://www.docker.com/) - make sure you have it installed.

Hive does not depend on a docker registry being accessible. Instead, base images come pre-built with every release - extract `hive_images.tar.gz` from the release download, then run `docker load -i <input_file>` on each file in them to load the base images.

Make sure you have installed the [dependencies](#dependencies).

### Setup

#### Configuration

The configuration is specified in .env, it is **recommended not to edit the file** but specify actual env variables to protect secrets.

**The following settings MUST be configured:**

- `HIVE_HOSTNAME_PLAIN=localhost` - Replace localhost with the domain/ip you will access hive from. The system will not work if this is not set correctly.
- `HIVE_COURSE_DIRS_PATH=./dummy/` - The host path where your course folder is. This will be mounted to hive. If this is your courses first time using Hive5, make sure this folder is empty at first. _Note that hive has R/W access to this volume_.
- `HIVE_CALENDAR_DIRS_PATH=./dummy/Calendars` - The host path where your ICS calendar files will live. This will be mounted to hive.
- `HIVE_TRASH_PATH=./dummy/Trash` - The host path where your deleted files will go. This will be mounted to hive.

**The following settings SHOULD be configured:**

- `HIVE_SECRET_KEY`, `HIVE_CORE_DATABASE_PASSWORD`, `HIVE_DATABASE_ADMIN_PASSWORD`, `HIVE_GRAFANA_DATABASE_PASSWORD`, `HIVE_GRAFANA_ADMIN_PASSWORD` - set these to safe (and cryptographically random) secrets or your students will be hacking your system.
- `HIVE_GRAFANA_ADMIN_PASSWORD` - Password for grafana's internal `admin` user, used by Hive admins to edit dashboards.
- `HIVE_CORE_WORKERS=10` - The number of workers the different services will spawn. It is recommended to set this to `(2 x $num_cores) + 1`.
- `HIVE_CORE_THREADS=8` - The number of threads for each worker.
- `HIVE_GRAFANA_DASHBOARDS_DIR` - Host path mounted as `/user-dashboards` in Grafana (set to `/dev/null` to disable host-synced user dashboards).
- `HIVE_GRAFANA_ANONYMOUS_ROLE` - Grafana role for users who don't log in (default `Viewer`, set to `Editor` to let segel edit dashboards).
- `HIVE_ENABLE_REGISTRATION`, `HIVE_REGISTRATION_SECRET`, `HIVE_ENABLE_PW_CHANGE` - Controls checker self-registration and password-change capability.
- `HIVE_LDAP_AUTHENTICATION`, `HIVE_LDAP_PROVIDER`, `HIVE_LDAP_SEARCH_DN_PATH`, `HIVE_LDAP_MASTER_USER`, `HIVE_LDAP_MASTER_PASSWORD` - LDAP login integration.
- `HIVE_POSTGRES_MAX_CONNECTIONS`, `HIVE_POSTGRES_SHARED_BUFFERS` - Postgres performance/capacity tuning.
- `HIVE_MAX_DOCKER_LOG_SIZE` - Per-container Docker log file size limit.
- `HIVE_DOCKER_SOCKET_URL`, `HIVE_WINDOWS_DOCKER_SOCKET_URL` - Autocheck Docker daemon endpoints (Linux/Windows).

NOTE: The database is configured to support up to 200 connections, make sure `HIVE_CORE_WORKERS` x `HIVE_CORE_THREADS` will not pass 200

### Running Hive

In the first run ONLY, run the following command:

```sh
./manage_hive.py init
```

From then on, hive is run as follows:

```sh
./manage_hive.py start
```

### Backing Up Hive

Hive persists course data (e.g. everything except users, helps and assignments) to the disk.  
Every change is done in real time.

You can back up media and DB by copying the DB and media folder.

Alternatively, for longer term backups or if POSTGRES version changes, it is recommended to export the DB:

```sh
./manage_hive.py backup_db --filename output.sql
```

And reimport using:

```sh
./manage_hive.py load_db --filename output.sql
```

### Updating Hive

It is recommended to back up the DB and media before updating.

Download the release you want to update to, re-load the base images and dependency images, then run:

```sh
./manage_hive.py update
```

### Monitoring and Management

Hive has multiple profiling services, mostly accessible to admins only. These services are accessible from the monitoring menu.

#### Dashboards

All data is aggregated in [Grafana](https://grafana.com/), which has both student & performance dashboards.  
This is the only endpoint also accessible to Segel users.
Segel gets read-only (viewer) access by default (`HIVE_GRAFANA_ANONYMOUS_ROLE=Editor` lets segel edit too), and admins can click `Sign in` in Grafana as `admin` with `HIVE_GRAFANA_ADMIN_PASSWORD` to edit dashboards.
Dashboard edits are stored in the `grafana` docker volume, so they survive restarts and updates but are lost on a fresh install. To keep a dashboard permanently, export its JSON and add it to `images/grafana/dashboards/`, or to the folder set in `HIVE_GRAFANA_DASHBOARDS_DIR`.

#### Management

- [pgadmin](https://www.pgadmin.org/) - db management (postgres stats are also enabled with this release)
- [rediscommander](https://github.com/joeferner/redis-commander) - cache management

#### Monitoring

- [prometheus](https://prometheus.io/) - django endpoint performance
- [cadvisor](https://github.com/google/cadvisor) - docker profiling
- [flower](https://github.com/mher/flower) - celery profiling & management

## Development mode

Hive can be set up in development mode. The development system maps the repo from the host to the guest to make development easy!

**Note that development mode requires a working internet connection.**

### Technologies

The backend (`core`) uses:

- [Django](https://www.djangoproject.com/) as the main framework
- [DRF](https://www.django-rest-framework.org/) to make it restfull
- [django-filter](https://django-filter.readthedocs.io/en/stable/) to allow front end filtering
- [drf-spectacular](https://drf-spectacular.readthedocs.io/en/latest/) to generate the SwaggerUI and schemas for the frontend code generation
- [gunicorn](https://gunicorn.org/) as its internal server
- [celery](https://docs.celeryq.dev/en/stable/) for tasks, communicating with Django over the redis cache

Note that the backend has a custom wrapper around DRF that adds support for clearance levels - Hanich, Checker, Segel, and Admin. Except for that our stack is pretty standard.

The frontend uses:

- [Typescript](https://www.typescriptlang.org/) for all code
- [Yarn](https://yarnpkg.com/) ([pnp](https://yarnpkg.com/features/pnp) enabled) as its package manager
- [React](https://reactjs.org/) for logic
- [vite](https://vitejs.dev/) as for build system
- [TanStack Router](https://tanstack.com/router/latest) for routing
- [MUI](https://mui.com/) for the UI
- [Redux](https://redux.js.org/) for tiny bits of global state
- [dnd kit](https://dndkit.com/) for drag and drop
- [formik](https://formik.org/) for forms
- [TanStack Query](https://tanstack.com/query/latest) for interfacing with the backend
- [orval](https://orval.dev) for generating react query hooks dynamically based on the backend's schema
- [fullcalendar](https://fullcalendar.io/) for the calendar

### Dependencies

It is recommended to set up a [virtual env](https://docs.python.org/3/tutorial/venv.html) (or e.g. [vf](https://virtualfish.readthedocs.io/en/latest/install.html) if you are using Fish) for python.

> When using `uv`, this all happens auto-magically 🪄

1. Hive's development environment assumes your IDE is [VScode](https://code.visualstudio.com/).
1. [Python](https://www.python.org/downloads/)
1. [UV](https://docs.astral.sh/uv/getting-started/installation/) (python package management)
1. [Yarn](https://yarnpkg.com/getting-started/install) (or with your [package](https://formulae.brew.sh/formula/yarn) [manager](https://linuxize.com/post/how-to-install-yarn-on-ubuntu-20-04/))
1. [Postgres](https://www.postgresql.org/download/) and [Psycopg2](https://www.psycopg.org/docs/install.html)

### Cloning

A regular `git clone` will download >1.5 GiB, instead use `git clone --filter=blob:limit=50k` which will download only <200 MiB.

That filter tells git to skip downloading the blobs above 50 KiB, and then only download them on demand (e.g. when checking-out older commits), making it entirely "transparent" to us.

### Environment

First, install all python project dependencies on host (so that VScode can find them, and so that pre-commit hooks work), as well as pre-commit itself:

```sh
cd core
uv sync
cd ..
pre-commit install
```

### VSCode

Open `Hive.code-workspace` to launch the project correctly.

Install all the recommended extensions.

Make sure to set VSCode to use the [project's typescript](https://yarnpkg.com/getting-started/editor-sdks#vscode) - it is already installed, so:

1. Press ctrl+shift+p in a TypeScript file
1. Choose "Select TypeScript Version"
1. Pick "Use Workspace Version" (from the frontend workspace)

### Running

First, build dependencies. Every time a package is added or base dockerfile changes, this should be run again.

```sh
./manage_hive.py --env dev build_deps
```

In the first run ONLY, run the following command:

```sh
./manage_hive.py --env dev init
```

In general, hive does not need to be rebuilt or restarted when changing files in development mode, but when needed, hive is run and rebuilt automatically as follows:

```sh
./manage_hive.py --env dev start
```

You'll also need to setup hive.org in your /etc/hosts file:

```sh
sudo bash -c 'echo "127.0.0.1 hive.org" >> /etc/hosts'
```

Then navigate to `hive.org`

Updating is nearly the same as in production:

```sh
./manage_hive.py --env dev update
```

### Backend APIs

To access the backend, a code generation library called [orval](https://orval.dev/) is used to create [ReactQuery](https://tanstack.com/query/latest/) hooks that access the backend, while preserving type safety.  
For editable objects, generic Edit and Create components are manually created in the folder `frontend/app/_components/rest`.

Every change to core that affects the API requires re-generating the hooks, to do that run: `./manage_hive.py --env dev generate_api`.

### Changes to DB Schema

```
docker compose exec core python manage.py makemigrations
```

```
docker compose exec core python manage.py migrate
```

### Testing

Hive creates a dummy DB in dev mode for testing. There are multiple useful function here:

1. `uv run pre-commit run --all-files` - Runs all linters
1. `docker compose exec core pytest` - Runs backend tests
1. `./playwright/playwright.py --workers 20` - Stress test, starts a bunch of chromes that login in as the students of the dummy course גדול and try to submit their current assignment. Make sure to assign a queue for their class before running.

### Upgrading Dependencies

#### Frontend

To upgrade packages:

```sh
docker compose exec frontend yarn upgrade-interactive
```

To upgrade yarn itself:

```sh
docker compose exec frontend yarn set version berry
```

#### Core

To view all installed packages and their dependencies:

```sh
uv tree
```

Choose which package you would like to upgrade and run:

```sh
uv add <package>@latest
```

or for dev packages:

```sh
uv add --dev <package>@latest
```

To keep package constraints as they are (in the `pyproject.toml`) and only upgrade the locked dependencies, run:

```sh
# All packages
uv lock --upgrade

# Specifiec package
uv lock --upgrade-package <package>
```

### Dummy users

The super user you created is a segel and is a super user.  
Other users are `checker0`, `segel1` to `segel3`, `checker4` to 6 and `hanich7` to 194.  
All of those have the password `123`.

### FAQ: Should Hive do _X_

[Do one thing and do it well](https://en.wikipedia.org/wiki/Unix_philosophy).

Hive's job is to assign exercises to students.

That's it.

Some things must be features of Hive because of this - for example, some sort of calendar parsing needs to be coupled with Hive to be able to start modules for students according to the schedule. And if we're already parsing it, then yes, we can show it to the Segel (to make sure we parsed it correctly), and if we already support that then it's probably fine to show it to Hanichim too.

Other things are not coupled with Hive, though, are better off being left elsewhere - e.g. twitter, achievements, radio...

### Troubleshooting

#### Developing on Windows

First, download WSL:

```sh
wsl --install
```

Make sure Unbutu integration is enabled:

![image](https://github.com/user-attachments/assets/962b022f-9d78-4e56-a2e3-bb3dfc8b3ca2)

If you encounter file access/permission issues when running `./manage_hive.py`, try working in a local, non-mounted, directory (i.e. not `/mnt/c/`).
