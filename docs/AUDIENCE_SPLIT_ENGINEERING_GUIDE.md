# VantaCore Audience Split — Software Engineering Lab

**Project:** Techsimp68/UATMS587 (Flask + Jinja + CSS + JavaScript)
**Feature branch:** `feat/audience-business-nerd-split`
**Dependency:** `fix/shared-layout-header-mobile-2026-12` (the shared-header cleanup PR)

## Learning outcomes

By the end of this lab you should be able to explain: (1) how URLs become Python function calls, (2) how content and presentation are separated, (3) how one data source supports multiple audience views, (4) why server-rendered links are reliable navigation, (5) how to design responsive and accessible interfaces, and (6) how to verify a feature before production deployment.

## 1 — Requirements before code

The product decision is **one VantaCore site with two audience experiences**, not two independently maintained websites. Requirements:

- `/` is a welcoming audience choice: Business or Fellow Nerd.
- `/business` is professional: capabilities, project comparison table, process, contact.
- `/nerd` is casual: game ideas, experiments, sticky-scroll project cards, workshop.
- The audience-specific pages must differ in **content AND layout**.
- Wolfie animation is out of scope today, but semantic animation slots remain in HTML.
- Existing Flask routes and the contact form must continue to function.
- No unsupported sales claims, fictional customers, revenue figures, or invented launches.
- No new authentication, analytics, payment processing, or adult-content access logic.

Why write requirements? Because "make it more professional" is subjective. A route, table, audience filter, or regression test is observable and testable.

## 2 — Trace the HTTP request

A user clicks "Enter Business." Their browser makes an HTTP GET request to `/business`.

The Flask application in `app.py` maps the path to a Python function:

```python
@app.route("/business")
def business():
    return render_template(
        "business.html",
        audience="business",
        services=BUSINESS_SERVICES,
        projects=projects_for("business"),
    )
```

The function does not construct HTML by hand. It passes data to the **Jinja template** `templates/business.html`. Jinja fills in variables and returns an HTML document. The browser downloads CSS and images and paints the layout.

The analogous `/nerd` route passes `audience="nerd"`, `NERD_INTERESTS`, and `projects_for("nerd")`.

**Computer science connection:** HTTP is a request/response protocol. This implementation is *stateless*: the selected audience lives in the URL, not in a login, cookie or server-side session. Direct links and browser Back work without special handling.

## 3 — Separate the model from the view

`catalog.py` stores all showcase projects. Each item has a stable `slug`, a `title`, a `status`, `audiences`, two possible summaries, and technologies.

```python
def projects_for(audience):
    if audience not in ("business", "nerd"):
        return []
    return [
        {**project, "summary": project[f"{audience}_summary"]}
        for project in PROJECTS
        if audience in project["audiences"]
    ]
```

**Line by line:**

1. Only the allowed audience identifiers can retrieve data. Invalid identifiers return an empty list.
2. A list comprehension iterates through the common project collection.
3. The `if` clause filters out irrelevant projects.
4. `{**project, "summary": ...}` makes a **new dictionary** rather than mutating the original.
5. The resulting `summary` key is copied from the audience-specific description.

Why? Imagine changing ForgeWell's status to "In progress." With two manually maintained HTML pages, one could still display "Planned." With one data record, the stage is identical in both views. This is the **single-source-of-truth principle** and an example of avoiding data duplication.

We deliberately did not introduce a relational database. A small static catalog in Python is easy to understand and test. A database/CMS becomes valuable when updates are frequent, different people are publishing, or admin editing is required.

**Editorial caveat:** "Concept" and "Prototype" statuses for items that had no stage on the old Home page should be verified before public marketing. The original project names and most stage labels came from the previous site.

## 4 — Template inheritance and DRY

All templates use `{% extends 'base.html' %}`. The base template owns the document skeleton: `<head>`, logo, mobile menu, navigation, footer, and shared script. The page-specific template fills blocks such as:

```jinja2
{% block title %}VantaCore | Business Solutions{% endblock %}
{% block content %}
  <section>... business-specific page ...</section>
{% endblock %}
```

This is the **Don't Repeat Yourself (DRY)** principle. If the VantaCore logo changes size, update `site.css`, not five individual pages.

Jinja escapes interpolated strings by default when rendering HTML, reducing the chance that project content accidentally becomes executable markup. It does not replace the need to validate inputs.

## 5 — Information architecture and interaction design

**Landing (`templates/index.html`, `static/css/home.css`):** Two equally prominent, link-based cards. The visual division communicates the choice without requiring visitors to read long descriptions. Wolfie is a static asset placeholder between the worlds.

**Business (`templates/business.html`, `static/css/business.css`):** Professional hierarchy: hero → capabilities → comparison table → approach → contact. The native HTML `<table>` uses `<thead>`, column `<th scope="col">`, and row `<th scope="row">`. This is semantically useful for assistive technology and easy to scan. On narrow screens, a scrollable wrapper preserves all columns rather than shrinking them into illegible text.

**Nerd (`templates/nerd.html`, `static/css/nerd.css`):** More visual typography, colorful panels, and sticky-scroll cards. CSS `position: sticky` keeps a card visible until the following card advances. The template computes each card's pixel offset and sets the `--stack-top` CSS custom property, which determines where it sticks. On mobile or when reduced motion is preferred, cards return to a simple vertical flow so overlapping panels do not harm readability.

Why two distinct layouts instead of two different color palettes? Because audience needs influence **information density, reading order and interaction patterns**, not just aesthetics.

## 6 — Progressive enhancement for Wolfie

The HTML includes hooks like:

```html
<article data-animation-scene="business-laptop">...</article>
<a href="/business" data-animation-trigger="enter-business">Enter Business</a>
```

Today, this is a normal anchor. The browser navigates even if JavaScript, Blender, Three.js, or the animation asset fails to load.

Later, we can attach an optional animation controller that listens for clicks, plays a short exit sequence, and then navigates. It must respect `prefers-reduced-motion` and provide a Skip button. Never replace the actual `href` with a JavaScript-only callback.

**Engineering principle:** A baseline must work before enhancements are added. Animation is a presentation feature, not a critical dependency for navigation.

## 7 — Contact context is not authorization

Business CTAs link to `/contact?audience=business`. Nerd CTAs link to `/contact?audience=nerd`. The form carries a hidden `audience` input, and the backend appends an allowlisted audience label to the email.

This is a **convenience and attribution field**, not proof of identity or permissions. Anyone can edit query parameters or form fields; the server must never trust them for security decisions.

The existing form validation, honeypot, and SMTP error handling were preserved from the earlier cleanup PR.

## 8 — Testing and continuous integration

Run locally with:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests -v
flask --app app run --debug
```

Then open `http://127.0.0.1:5000/`, `/business` and `/nerd`. Check mobile width, keyboard Tab navigation, and the browser back button.

Automated tests assert that the landing contains both real URLs; each audience sees the correct catalog entries; the business view has a table; the nerd view has a stack; the shared project status agrees across both; the contextual contact view renders; and legacy paths still respond.

This is a **regression test suite**: it prevents future changes from silently breaking behavior that works today. GitHub Actions runs the tests on pull requests. The Azure deploy job remains guarded so it only runs on pushes to `main`.

## 9 — Branching, deployment and risk management

PR #4 fixes the shared foundation. This feature branch starts from PR #4, not directly from `main`.

Why? Making the split depend on a consistent shared header avoids duplicating or undoing the earlier cleanup.

Safe merge order:

1. Review and merge PR #4 into `main`.
2. Rebase or retarget the audience-split PR onto `main` and review its focused diff.
3. Confirm GitHub Actions and manually inspect desktop/mobile layouts.
4. Merge the feature PR; only then does the existing Azure deployment run.

A temporary Azure address is sufficient. DNS and a custom domain are independent of these application paths.

## 10 — File responsibilities

| File | Responsibility |
|---|---|
| `app.py` | HTTP routes, request handling, contact API |
| `catalog.py` | Central content records, audience filtering |
| `templates/base.html` | Shared header, navigation, footer, metadata |
| `templates/index.html` | Choose Business / Fellow Nerd |
| `templates/business.html` | Professional content and project table |
| `templates/nerd.html` | Creative content and project scroll stack |
| `templates/contact.html` | Audience-specific contact introduction |
| `static/css/site.css` | Shared colors, header and responsive rules |
| `static/css/home.css` | Gateway styling |
| `static/css/business.css` | Business layout |
| `static/css/nerd.css` | Nerd layout |
| `tests/test_site.py` | Automated behavioral assertions |

## 11 — Suggested student exercises

**Exercise A (easy):** Add a new project to `catalog.py` with `audiences=("nerd",)`. Predict which page will show it before refreshing.

**Exercise B (intermediate):** Give a project both audience tags and write two versions of its summary. Explain why its status is still shared.

**Exercise C (intermediate):** Use browser developer tools to shrink the page. Explain how the `@media` queries change from two columns to one.

**Exercise D (advanced):** Add an optional 400ms CSS transition to the landing, but make sure direct navigation and reduced-motion settings still work.

**Exercise E (testing):** Write a test asserting that a business-only project cannot appear in `/nerd`. Deliberately change the audience tag to make it fail, then fix it.

## 12 — Scope and limits

This pull request does **not** implement Blender rigs, 3D animation playback, a CMS, paid storefront, membership, Obsidian Bloom, Demonic Entertainment, or age-verification rules. Those should be separate, reviewable projects.

The present feature provides durable navigation and audience-specific information architecture. Visual quality should still be checked in an actual browser before production merge.
