## Requirements
I assume you already have a recent python3 version installed (otherwise you can delete this repo from your computer).

You can install the dependencies with pip:

```bash
pip install -r requirements.txt
```

## How to run the test server
You can simply run a flask server with the following command:

```bash
flask --app app run
```

Then you can now access the website at http://localhost:5000 in your web browser.

## How to build the static website
You can run the following command to build the static website:

```bash
python build.py
```

This will generate a `dist/` directory that contains the static files of the website. You can then deploy the contents of the `dist/` directory.

## Project structure
```
.
├── app.py
├── content
│   ├── members
│   │   ├── alumni.json
│   │   ├── collaborators.json
│   │   ├── main.json
│   │   ├── phd.json
│   │   └── post-doc.json
│   ├── news
│   ├── pages
│   └── publications.bib
├── README.md
├── renderer.py
├── requirements.txt
├── static
│   ├── css
│   │   └── style.css
│   └── img
│       ├── logo.png
│       ├── logo-small.png
│       └── members
└── templates
    ├── 404.html
    ├── base.html
    ├── hline.html
    ├── home.html
    ├── member_card.html
    ├── members.html
    ├── news.html
    ├── news_page.html
    ├── page.html
    └── publications.html
```

- `app.py`: The main Flask application that defines the routes and handles the requests.
- `renderer.py`: A helper module that contains functions to render the content from the JSON files
- `content/`: A directory that contains the content of the website, including member information, news, pages, and publications.
- `static/`: A directory that contains the static files such as CSS and images.
- `templates/`: A directory that contains the HTML templates for rendering the web pages.
- `content/members/`: A directory that contains JSON files for different types of members (alumni, collaborators, main, phd, post-doc).
- `content/news/`: A directory that contains Markdown files for news articles.
- `content/pages/`: A directory that contains Markdown files for static pages (e.g., about us, contact, etc.).
- `content/publications.bib`: A BibTeX file that contains the publications.
- `static/img/members/`: A directory that contains the profile pictures of the members.

## TODO
- [ ] Deploy the website to a hosting service (e.g., Heroku, AWS, etc.). For now, you can run it locally on localhost:5000.
- [ ] Add a script that automatically generates a static HTML pages of the website.
- [ ] Fill the website with content.
- [ ] Add a contact form or contact information.