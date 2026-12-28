from flask import Flask, render_template
import os


def create_app():
    base_dir = os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )

    app = Flask(
        __name__,
        template_folder=os.path.join(
            base_dir,
            "templates"
        ),
        static_folder=os.path.join(
            base_dir,
            "static"
        )
    )

    app.config["JSON_SORT_KEYS"] = False

    # ---------------------------------------------------------
    # Main Dashboard
    # ---------------------------------------------------------

    @app.route("/")
    def dashboard():
        return render_template("index.html")

    # ---------------------------------------------------------
    # API Routes
    # ---------------------------------------------------------

    from app.routes import api

    app.register_blueprint(api)

    return app
