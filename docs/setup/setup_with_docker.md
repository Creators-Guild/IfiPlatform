# Setup with Docker (recommended)

Last updated: 2026-12-15

The recommended way to run the project on your own computer. One step
installs everything: Python, the packages, a PostgreSQL database and some
test content. You don't need to know Docker to follow this. If
you're curious what it does, read the [Docker guide](docker_guide.md).

**Before you start:** [get the code](get_the_code.md). You need the
`IfiPlatform` folder on your computer.

**Is your laptop big enough?** You need about **10 GB of free disk space**
and at least **8 GB of memory (RAM)**. Where to see it:
- **Windows:** Settings → System → **About** (memory) and **Storage** (disk space)
- **macOS:** Apple menu → **About This Mac** (memory), and **More Info** → **Storage** (disk space)
- **Linux:** `free -h` (memory) and `df -h ~` (disk space) in a terminal

Less than 8 GB of memory, or not enough space? Use the
[setup without Docker](setup_without_docker.md) instead. It needs much less.

## 1. Install the tools
⏱️ 10–30 minutes, mostly downloading.

You need two programs:
- **Docker**, which runs the site. How you install it depends on your computer: open yours below.
- [Visual Studio Code](https://code.visualstudio.com/) with the **Dev Containers** extension (by Microsoft).

<details>
<summary><b>Windows</b></summary>

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/). If it asks to set up WSL or to restart the computer, say yes. Then start Docker Desktop and leave it running.

</details>

<details>
<summary><b>macOS</b></summary>

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/). Pick **Apple Silicon** or **Intel chip**: the Apple menu → **About This Mac** shows which one you have. Then start Docker Desktop and leave it running.

</details>

<details>
<summary><b>Linux</b></summary>

On Linux you install Docker without Docker Desktop. Do these four steps in a terminal, once.

**1. Install Docker.** Open [Docker's install guide](https://docs.docker.com/engine/install/), click your Linux (for example Ubuntu or Fedora), and follow the steps under **"Install using the apt repository"** (Ubuntu) or **"Install using the rpm repository"** (Fedora).

> [!WARNING]
> Don't use `sudo apt install docker.io`. That Docker can be too old for this project.

**2. Start Docker,** now and every time your computer starts:
```bash
sudo systemctl enable --now docker
```

**3. Let yourself use Docker** without typing `sudo`:
```bash
sudo usermod -aG docker $USER
```

> [!IMPORTANT]
> Then log out and log in again (or restart the computer). Without this step, VS Code can't use Docker and you get `permission denied`.

**4. Check that it works:**
```bash
docker run hello-world
docker compose version
```
The first command prints "Hello from Docker!". The second must show version 2.24 or newer.

</details>

✅ **Done when:** Docker is running (Docker Desktop says **Engine running**, or `docker run hello-world` works on Linux), and VS Code has the Dev Containers extension.

## 2. Open the project in the container
⏱️ 5–15 minutes the first time, seconds after that.

1. Open the repo's root folder (`IfiPlatform`) in VS Code.
2. VS Code shows a popup: **"Reopen in Container"**. Click it. (No popup? Open the Command Palette with Ctrl+Shift+P, or Cmd+Shift+P on macOS, and run `Dev Containers: Reopen in Container`.)
3. Wait. The first time takes a few minutes, because Docker downloads Python and PostgreSQL and installs the packages. Later starts take seconds.

While it starts, the container sets up the database, fills it with test pages and starts the website. The [Docker guide](docker_guide.md#what-happens-when-you-click-reopen-in-container) shows each step.

✅ **Done when:** the bottom-left corner of VS Code says **Dev Container: IfiPlatform**, and port 8000 has a green dot in the **Ports** panel.

## 3. Open the site
Go to http://localhost:8000.

The test content comes with a superuser: log in as `admin` with the password `admin`. It works both in Wagtail, where you edit pages (http://localhost:8000/wagtail-admin), and in the Django admin, with users and raw database tables (http://localhost:8000/admin). The login only exists in your local database.

✅ **Done when:** you see the front page, and you can log in as `admin` / `admin`.

## 4. You're in
- The VS Code terminal now runs **inside** the container, and you're already in the `ifiplatform/` folder, where `manage.py` is.
- You don't need a venv or a `.env` file. A `.env` is only for optional keys, like the DeepL key: see [Keys and tokens](docker_guide.md#keys-and-tokens-env).
- The site reloads when you save a file, so you don't need to run `runserver`. Just refresh the browser.

Want to be sure everything works? Run the quick tests in the VS Code terminal:
```bash
python manage.py test --exclude-tag=slow
```

Something wrong? See [If something goes wrong](docker_guide.md#if-something-goes-wrong).

## Next
- New to Django? Read [How this project works](../guides/how_this_project_works.md). It explains the folders and where to find things.
- Make your first change: [Make a change, step by step](../../CONTRIBUTING.md#2-make-a-change-step-by-step).
- Using Docker day to day (restart or rebuild, your own extensions, fixing problems): [Docker guide](docker_guide.md).
