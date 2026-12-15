# Get the code

Last updated: 2026-12-15

The first step, before you set up the site. You get a copy of the repo on
your own computer: a folder called `IfiPlatform`. First install Git, then
pick the way that fits you.

## Install Git (once)
⏱️ About 5 minutes.

Git is the program that copies the code and keeps track of your changes.
Check if you have it: open a terminal and type `git --version`. If it
prints a version number, you have it. Skip to [Which one are you?](#which-one-are-you)

<details>
<summary><b>Windows</b></summary>

Download [Git for Windows](https://git-scm.com/download/win) and install
it. Click **Next** on every page: the default choices are fine. Then use
**Git Bash** (from the Start menu) as your terminal for the commands on
this page.

</details>

<details>
<summary><b>macOS</b></summary>

Open **Terminal** and type `git --version`. If Git is missing, your Mac
offers to install the "command line developer tools". Click **Install**.
That's normal and safe, and takes a few minutes.

</details>

<details>
<summary><b>Linux</b></summary>

Usually already there. If not, run `sudo apt install git` (Ubuntu) or
`sudo dnf install git` (Fedora).

</details>

✅ **Done when:** `git --version` prints a version number.

## Which one are you?

| You are a… | If… | You |
| --- | --- | --- |
| **Contributor** | You don't have write access to the repo. This is most people. | [Fork, then clone your fork](#contributor-fork-and-clone) |
| **Collaborator** | You were given write access to the repo. | [Clone the repo directly](#collaborator-clone) |

> [!TIP]
> Not sure? You're a contributor.

> [!IMPORTANT]
> Copy the address that starts with `https://`. Already use SSH keys with GitHub? The `git@` address works too: see [Using SSH](#log-in-to-github-once) at the end of this page.

**Rather click than type commands?** Install [GitHub Desktop](https://desktop.github.com/). Each section below says how to do it there.

## Contributor: fork and clone
⏱️ About 5 minutes.

**Fork** the repo on GitHub (the "Fork" button at the top right), then clone your fork and connect it to the main repo:
```bash
git clone https://github.com/<your-username>/IfiPlatform.git
cd IfiPlatform
git remote add upstream https://github.com/Creators-Guild/IfiPlatform.git
```
`origin` is now your own fork, which is where you push. `upstream` is the main repo, where you get everyone else's changes:

![Fork and clone: upstream is our repo, origin is your fork, and your clone is on your computer](images/fork_and_clone.svg)

You only fork and clone once. After that the work goes in a loop: get the latest code from `upstream`, push your branch to `origin`, and open a pull request back to `upstream`.

<details>
<summary><b>With GitHub Desktop</b></summary>

Fork the repo on GitHub as above, then in GitHub Desktop choose **File → Clone repository** and pick your fork. When it asks how you plan to use the fork, choose **"To contribute to the parent project"**. That sets up the connection to the main repo for you.

</details>

✅ **Done when:** you have an `IfiPlatform` folder, and `git remote -v` lists both `origin` and `upstream`.

## Collaborator: clone
Clone the main repo directly. You don't need a fork:
```bash
git clone https://github.com/Creators-Guild/IfiPlatform.git
cd IfiPlatform
```
Don't add an `upstream` remote. `origin` already is the main repo, so you use `origin` wherever the guides say `upstream`:

![Clone as a collaborator: origin is our repo, you push your branch to it and open a pull request into main](images/clone_collaborator.svg)

You only clone once. After that the work goes in a loop: get the latest code from `origin`, push your branch to `origin`, and open a pull request from your branch into `main`. The commands are listed in [For collaborators](../guides/collaborators.md).

<details>
<summary><b>With GitHub Desktop</b></summary>

Choose **File → Clone repository** and pick `Creators-Guild/IfiPlatform`. It doesn't ask about a fork.

</details>

✅ **Done when:** you have an `IfiPlatform` folder, and `git remote -v` lists `origin`.

## Tell Git who you are (once)
Your commits need your name and email. Do this once, on your own computer, not inside the container:
```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```
Don't want your email to be public? Use the no-reply address from GitHub → **Settings → Emails**. It looks like `12345678+username@users.noreply.github.com`.

You log in to GitHub later, the first time you push. [Log in to GitHub](#log-in-to-github-once) below shows how.

✅ **Done when:** `git config user.name` prints your name.

## Optional: a faster site on Windows
With Docker on Windows, the site works from a normal folder, but it can be slow: pages take longer to load after you save a file. Keeping the code inside WSL (a small Linux inside Windows) makes it faster. Only do this if the site feels too slow. It needs the terminal: GitHub Desktop can't clone into WSL.

<details>
<summary><b>Show the steps</b></summary>

1. **Get Ubuntu.** Open PowerShell as administrator (right-click it → **Run as administrator**) and run `wsl --install -d Ubuntu`. Restart if it asks. Then open **Ubuntu** from the Start menu and pick a username and password.
2. **Clone in Ubuntu.** In the Ubuntu terminal, clone as shown above for [contributors](#contributor-fork-and-clone) or [collaborators](#collaborator-clone). Ubuntu has its own Git settings, so do [Tell Git who you are](#tell-git-who-you-are-once) there too.
3. **Open it in VS Code:**
   ```bash
   cd IfiPlatform
   code .
   ```
   If VS Code asks to install the **WSL** extension, say yes. Then continue with Reopen in Container as usual.

</details>

## Next: run the site
You have the code. Now get the site running:
- [Setup with Docker](setup_with_docker.md) (recommended)
- [Setup without Docker](setup_without_docker.md)

## Log in to GitHub (once)
You don't need this yet. Cloning needs no login, but pushing does, so come back here the first time you push. Do it on your own computer: if you use Docker, VS Code shares this login with the container.

GitHub doesn't accept your password in the terminal: you get `Authentication failed` even when it's right. Log in through the browser instead. VS Code does this for you: the first time you run `git push` in VS Code's terminal, a pop-up asks you to sign in to GitHub. Click **Allow**, log in in the browser window that opens, and go back to VS Code. You only do this once.

The same pop-up comes if you push from VS Code's **Source Control** panel instead. That's the panel for Git with buttons instead of commands. Open it with the branch-shaped icon in the left sidebar, or <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>G</kbd> (Mac: <kbd>Cmd</kbd>+<kbd>Shift</kbd>+<kbd>G</kbd>).

<details>
<summary><b>Other ways to log in</b></summary>

- **Windows:** Git for Windows opens a GitHub login window the first time you push. Choose **Sign in with your browser**.
- **GitHub CLI**, if you have it: run `gh auth login`, pick **GitHub.com**, **HTTPS** and **Login with a web browser**.

</details>

<details>
<summary><b>Logged in as the wrong user?</b></summary>

The push fails with `Permission to Creators-Guild/… denied to <someone else>` or a `403`. Your computer remembers another GitHub account. Remove the saved login, and the next push asks you to log in again:
- **Mac:** open **Keychain Access**, search for `github.com`, and delete the entry.
- **Windows:** open **Credential Manager → Windows Credentials**, and remove `git:https://github.com`.
- **GitHub CLI:** `gh auth switch`, or `gh auth logout` and then `gh auth login`.

Want to push as a different account in this repo only, and keep your computer's usual login for everything else? Run `ifi account switch <username>`. [Docker guide](docker_guide.md#another-github-account-in-the-container) explains it.

</details>

<details>
<summary><b>GitHub Desktop</b></summary>

GitHub Desktop has its own login (**Settings → Accounts**, on Windows **File → Options → Accounts**). It doesn't log in the terminal, and the terminal login doesn't log in GitHub Desktop.

</details>

<details>
<summary><b>Using SSH</b></summary>

If you already push to GitHub with an SSH key, the `git@` address works here too. In the container, VS Code lends it your key from your own computer, so the key must be loaded there first:

1. **On your own computer,** run `ssh-add`, then `ssh-add -l`. It should list your key. On Windows, first start the **OpenSSH Authentication Agent** service (Start menu → **Services**, set it to **Automatic**, then **Start**).
2. **In the container terminal,** test it:
   ```bash
   ssh -T git@github.com
   ```
   The first time, it asks if you trust GitHub: type `yes`. It should answer "Hi &lt;your-username&gt;! You've successfully authenticated".

`ifi check` shows a ⚠️ about the SSH address. If pushing works, you can ignore it.

Rather switch to HTTPS? `ifi pull-request` offers it when SSH fails, or run `git remote set-url origin https://github.com/<your-username>/IfiPlatform.git`.

</details>
