# Muhammad Hadi — portfolio

Static site (plain HTML, CSS and JavaScript). No build step.

Deploy on Vercel: import this repository, leave Framework Preset on **Other**, no build command, output directory = root.

## Adding new work

`python3 tools/add_project.py --help` adds one project behind the right door (graphic, video, photo, ui, ai).
It converts the files, edits `index.html` and checks it. Vercel publishes each push to `main`.
