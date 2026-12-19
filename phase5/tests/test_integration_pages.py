"""Exercise Flask routes and rendered pages with the test database."""

from html.parser import HTMLParser

from src.extensions import db
from src.models import ActivityLog, Notification, Task, User


class FormElements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_pages_render(client, app):
    task_id = app.config['TEST_TASK_ID']
    workspace_id = app.config['TEST_WORKSPACE_ID']
    for path in ('/', f'/workspaces/{workspace_id}', f'/tasks/{task_id}/checklist',
                 f'/tasks/{task_id}/comments', f'/workspaces/{workspace_id}/activity',
                 '/notifications'):
        response = client.get(path)
        assert response.status_code == 200, path
        assert b'<h1>' in response.data, path


def test_notification_can_be_marked_read(client, app):
    with app.app_context():
        user = User.query.filter_by(email='demo@example.com').one()
        notification = Notification(recipient_id=user.id, task_id=app.config['TEST_TASK_ID'],
                                    kind='test', message='Test notification')
        db.session.add(notification)
        db.session.commit()
        notification_id = notification.id

    response = client.post('/notifications/read', data={'notification_ids': str(notification_id)})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Notification, notification_id).read_at is not None


def test_task_creation_and_assignment_are_logged(client, app):
    workspace_id = app.config['TEST_WORKSPACE_ID']
    with app.app_context():
        stage_id = db.session.get(Task, app.config['TEST_TASK_ID']).stage_id
        user_id = User.query.filter_by(email='demo@example.com').one().id
    response = client.post(f'/workspaces/{workspace_id}/tasks',
                           data={'title': 'Integration task', 'stage_id': str(stage_id)})
    assert response.status_code == 302
    with app.app_context():
        task_id = Task.query.filter_by(title='Integration task').one().id
    response = client.post(f'/tasks/{task_id}/assign', data={'user_id': str(user_id)})
    assert response.status_code == 302
    with app.app_context():
        assert ActivityLog.query.filter_by(entity_type='task', entity_id=task_id, action='created').count() == 1
        assert ActivityLog.query.filter_by(entity_type='task', entity_id=task_id, action='assigned').count() == 1
        assert Notification.query.filter_by(task_id=task_id, recipient_id=user_id, kind='task_assigned').count() == 1


def test_primary_forms_have_labels_and_submit_buttons(client, app):
    task_id = app.config['TEST_TASK_ID']
    for path, field_id in ((f'/tasks/{task_id}/checklist', 'new-item'),
                           (f'/tasks/{task_id}/comments', 'new-comment')):
        parser = FormElements()
        parser.feed(client.get(path).get_data(as_text=True))
        assert any(tag == 'label' and attrs.get('for') == field_id for tag, attrs in parser.tags)
        assert any(attrs.get('id') == field_id for _, attrs in parser.tags)
        assert any(tag == 'button' and attrs.get('type') == 'submit' for tag, attrs in parser.tags)
