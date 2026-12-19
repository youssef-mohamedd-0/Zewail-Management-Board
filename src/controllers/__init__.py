def _blueprints():
    from .workspace import bp as workspace_bp
    from .board import bp as board_bp
    from .auth_routes import auth_bp
    from .task_controller import bp as task_bp
    from .communication_controller import bp as communication_bp
    return [auth_bp,workspace_bp,board_bp,task_bp,communication_bp]
def register_blueprints(app):
    for blueprint in _blueprints(): app.register_blueprint(blueprint)
