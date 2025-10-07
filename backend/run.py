from flask.cli import FlaskGroup
from app import create_app
from cli import register_cli

app = create_app()
register_cli(app)

cli = FlaskGroup(create_app=lambda: app)

if __name__ == "__main__":
  cli()
