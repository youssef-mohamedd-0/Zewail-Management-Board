from flask import Flask, redirect, url_for
from src.zewail_board.controllers.auth_controller import auth_bp
from src.zewail_board.controllers.profile_controller import profile_bp

app = Flask(__name__)
app.secret_key = "zewail-board-secret"

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)


@app.route("/")
def home():
    return redirect(url_for("auth.login"))


if __name__ == "__main__":
    app.run(debug=True)