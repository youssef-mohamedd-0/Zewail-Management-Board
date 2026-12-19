from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from extensions import db
from models import User
from forms import RegisterForm, LoginForm, ProfileForm, PasswordForm

auth_bp=Blueprint('auth',__name__)
@auth_bp.route('/register',methods=['GET','POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('workspace.list_workspaces'))
    form=RegisterForm()
    if form.validate_on_submit():
        email=form.email.data.strip().lower()
        if User.find_by_email(email): flash('An account with this email already exists.','danger')
        else:
            user=User(name=form.name.data.strip(),email=email); user.set_password(form.password.data); db.session.add(user); db.session.commit(); login_user(user); flash('Account created.','success'); return redirect(url_for('workspace.list_workspaces'))
    return render_template('auth/register.html',form=form)
@auth_bp.route('/login',methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('workspace.list_workspaces'))
    form=LoginForm()
    if form.validate_on_submit():
        user=User.find_by_email(form.email.data)
        if user and user.check_password(form.password.data): login_user(user,remember=form.remember.data); return redirect(request.args.get('next') or url_for('workspace.list_workspaces'))
        flash('Email or password is incorrect.','danger')
    return render_template('auth/login.html',form=form)
@auth_bp.post('/logout')
@login_required
def logout(): logout_user(); flash('You have been logged out.','success'); return redirect(url_for('auth.login'))
@auth_bp.route('/profile',methods=['GET','POST'])
@login_required
def profile():
    form=ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.name=form.name.data.strip(); db.session.commit(); flash('Profile updated.','success'); return redirect(url_for('auth.profile'))
    return render_template('auth/profile.html',form=form)
@auth_bp.route('/profile/password',methods=['GET','POST'])
@login_required
def change_password():
    form=PasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data): flash('Current password is incorrect.','danger')
        else: current_user.set_password(form.new_password.data); db.session.commit(); flash('Password changed.','success'); return redirect(url_for('auth.profile'))
    return render_template('auth/password.html',form=form)
@auth_bp.route('/admin/users',methods=['GET','POST'])
@login_required
def admin_users():
    if current_user.system_role != 'admin': abort(403)
    from models import ActivityLog
    users=User.query.order_by(User.name).all()
    if request.method=='POST':
        target=db.session.get(User,request.form.get('user_id',type=int))
        role=request.form.get('system_role')
        if target and role in ('member','admin') and target.id != current_user.id:
            target.system_role=role; db.session.commit(); flash('System role updated.','success')
        else: flash('Invalid role change.','danger')
        return redirect(url_for('auth.admin_users'))
    return render_template('auth/admin_users.html',users=users)
