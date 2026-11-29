# Blog Django

A blog project: posts, categories, tags, comments and users who log in with email.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements/dev.txt
cp settings/.env.example settings/.env   # then put your own secret key there
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Admin: http://127.0.0.1:8000/admin/ (the address is `BLOG_ADMIN_URL` in `settings/.env`).

## Project structure

```
settings/      conf.py (.env + libraries) → base.py (shared) → env/local.py, env/prod.py
apps/users/    custom User: login with email
apps/blog/     Category, Tag, Post, Comment, admin, seed, queries
templates/     admin/index.html — the dashboard
```

## Seeding

```bash
python manage.py seed                       # 20 users, 100 posts, 500 comments
python manage.py seed --users 50 --posts 300 --comments 1500
python manage.py seed --clear               # delete old data first (superusers stay)
python manage.py seed --help
```

| Argument | Default | Description |
|---|---|---|
| `--users` | 20 | Number of users to create |
| `--posts` | 100 | Number of posts to create |
| `--comments` | 500 | Number of comments to create |
| `--clear` | off | Delete existing data before seeding |

All seed users have the password `SEED_PASSWORD` from `apps/blog/management/commands/seed.py`.

Posts get a random date in the last 365 days, about 30% of them are "edited" 1–30 days later,
and every comment is written after its post.

Example:

```
$ python manage.py seed --users 50 --posts 300 --comments 1500
Users:        50 created
Categories:    8 created
Tags:         20 created
Posts:       300 created
Comments:   1500 created
Done in 2.41 seconds
```

## Admin

The admin uses [Django Unfold](https://unfoldadmin.com/):

- dashboard with cards, a bar chart, top authors and progress bars;
- sidebar menu with a drafts badge, `Ctrl+K` search, Local / Production badge;
- tabs All / Published / Drafts above the posts;
- filters, autocomplete, colored labels, row sections, actions, WYSIWYG editor.

Screenshots (`docs/screenshots/`):

- `dashboard.png`
- `posts-list-filters.png`
- `post-edit.png`
- `users-list.png`

## Queries

```bash
python manage.py queries                    # all queries except 40–44 (they change the data)
python manage.py queries --number 31        # only query 31
python manage.py queries --number 6 --sql   # also print the SQL
```

Example:

```
$ python manage.py queries --number 31
#31 categories_with_post_count — 1 SQL query
  Python {'post_count': 16}
  Databases {'post_count': 13}
  ...
  (8 rows)
```

To get fresh data after queries 40–44: `python manage.py seed --clear`.
