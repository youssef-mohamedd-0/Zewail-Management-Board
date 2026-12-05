from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length


class WorkspaceForm(FlaskForm):
    name = StringField(
        "Workspace name",
        validators=[DataRequired(message="Name is required."), Length(max=150)],
        filters=[lambda value: value.strip() if value else value],
    )
    description = TextAreaField("Description", validators=[Length(max=2000)])
class EmptyForm(FlaskForm):
    pass
class AddMemberForm(FlaskForm):
    email = StringField("Member email", validators=[DataRequired(), Length(max=255)])
    submit = SubmitField("Add member")