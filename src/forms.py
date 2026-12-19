from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, SelectField
from wtforms.validators import DataRequired, Length, Optional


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


class RoleForm(FlaskForm):
    role = SelectField(
        "Role",
        choices=[("leader", "Leader"), ("member", "Member"), ("viewer", "Viewer")],
    )


def _strip(value):
    return value.strip() if value else value


class BoardForm(FlaskForm):
    name = StringField(
        "Board name",
        validators=[DataRequired(message="Name is required."), Length(max=100)],
        filters=[_strip],
    )
    description = TextAreaField("Description", validators=[Length(max=2000)])


class ColumnForm(FlaskForm):
    title = StringField(
        "Stage name",
        validators=[DataRequired(message="Stage name is required."), Length(max=50)],
        filters=[_strip],
    )


class DeleteColumnForm(FlaskForm):
    destination = SelectField("Move tasks to", coerce=int, validators=[Optional()], validate_choice=False)
from wtforms import PasswordField, BooleanField, DateField, SelectMultipleField
from wtforms.validators import Email, EqualTo, ValidationError
class RegisterForm(FlaskForm):
    name=StringField('Full name',validators=[DataRequired(),Length(min=2,max=100)],filters=[_strip])
    email=StringField('Email',validators=[DataRequired(),Email(),Length(max=255)],filters=[_strip])
    password=PasswordField('Password',validators=[DataRequired(),Length(min=8,max=128)])
    confirm=PasswordField('Confirm password',validators=[DataRequired(),EqualTo('password')])
class LoginForm(FlaskForm):
    email=StringField('Email',validators=[DataRequired(),Email()],filters=[_strip]); password=PasswordField('Password',validators=[DataRequired()]); remember=BooleanField('Remember me')
class ProfileForm(FlaskForm):
    name=StringField('Name',validators=[DataRequired(),Length(min=2,max=100)],filters=[_strip])
class PasswordForm(FlaskForm):
    current_password=PasswordField('Current password',validators=[DataRequired()]); new_password=PasswordField('New password',validators=[DataRequired(),Length(min=8,max=128)]); confirm=PasswordField('Confirm new password',validators=[DataRequired(),EqualTo('new_password')])
class TaskForm(FlaskForm):
    title=StringField('Title',validators=[DataRequired(),Length(max=150)],filters=[_strip]); description=TextAreaField('Description',validators=[Length(max=5000)]); priority=SelectField('Priority',choices=[('Low','Low'),('Medium','Medium'),('High','High'),('Urgent','Urgent')]); due_date=DateField('Due date',validators=[Optional()],format='%Y-%m-%d'); assignees=SelectMultipleField('Assignees',coerce=int); labels=StringField('Labels (comma-separated)',validators=[Length(max=500)])
class CommentForm(FlaskForm):
    body=TextAreaField('Comment',validators=[DataRequired(),Length(max=4000)],filters=[_strip])
class ChecklistForm(FlaskForm):
    text=StringField('Checklist item',validators=[DataRequired(),Length(max=300)],filters=[_strip])
