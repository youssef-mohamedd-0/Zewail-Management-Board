# Zewail-Management-Board

## Local prototype setup

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
..venv\Scripts\python.exe -m flask --app "management_board:create_app" init-db
..venv\Scripts\python.exe -m flask --app "management_board:create_app" seed-demo
..venv\Scripts\python.exe -m flask --app "management_board:create_app" run --debug
```

Open `http://127.0.0.1:5000/tasks/1/comments` to try the prototype. The demo identity is temporary until team authentication is integrated. SMTP notifications require `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, and optional `SMTP_USERNAME` / `SMTP_PASSWORD` environment settings. Set a private `SECRET_KEY` before deployment.

Open `http://127.0.0.1:5000/tasks/1/checklist` to try adding, editing, and completing checklist items.

Team members:
Abdelrahman Rehab 202510201
Youssef Mohammed 202509590
Asser Ibrahim 202508576
Ahmed Galal 202505406

This is Zewail's own Management Board system made for project Teams to use to organize the tasks, keep on track with the tasks current status, and communicate with one to another faster through the application! It's the go-to Management board every Zewailian should use for their course projects.
