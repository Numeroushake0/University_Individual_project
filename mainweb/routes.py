from flask import render_template, url_for, flash, redirect, request, jsonify
from flask_login import login_user, current_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from app import app, db
from models import User, Hardware, SavedBuild
from logic import calculate_best_build
from parsers import parse_product_data, generate_build_review
from datetime import datetime, timezone

def admin_required():
    if not current_user.is_authenticated or current_user.role != 'admin':
        flash('Доступ заборонено!', 'danger')
        return False
    return True

@app.route('/')
@app.route('/home')
def home():
    return render_template('index.html', title='Головна')

@app.route('/catalog')
def catalog():
    cat = request.args.get('category')
    items = Hardware.query.filter_by(category=cat).all() if cat else Hardware.query.all()
    return render_template('catalog.html', title='Каталог', items=items, current_category=cat)

@app.route('/product/<int:item_id>')
def product_detail(item_id):
    return render_template('product_detail.html', item=Hardware.query.get_or_404(item_id))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('home'))
    if request.method == 'POST':
        user = request.form.get('username')
        if User.query.filter_by(username=user).first():
            flash('Ім\'я зайняте.', 'danger')
        else:
            db.session.add(User(username=user, password=generate_password_hash(request.form.get('password')), 
                               role='admin' if User.query.count() == 0 else 'user'))
            db.session.commit()
            return redirect(url_for('login'))
    return render_template('register.html', title='Реєстрація')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('home'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and check_password_hash(user.password, request.form.get('password')):
            login_user(user)
            return redirect(url_for('home'))
        flash('Помилка входу.', 'danger')
    return render_template('login.html', title='Вхід')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/configurator', methods=['GET', 'POST'])
def configurator():
    best_build = None
    if request.method == 'POST':
        try:
            user_prefs = {
                'budget': float(request.form.get('budget') or 0),
                'socket': request.form.get('socket'),
                'power': request.form.get('power'),
                'color': request.form.get('color')
            }
            
            best_build = calculate_best_build(user_prefs)
            
            if best_build and 'parts' in best_build:
                ai_analysis = generate_build_review(best_build['parts'], best_build['total_price'])
                best_build['ai_review'] = ai_analysis
            
            if not best_build: 
                flash('Підходящих збірок за вашими критеріями не знайдено. Спробуйте змінити параметри.', 'warning')
        except Exception as e:
            print(f"DEBUG: Помилка конфігуратора: {e}")
            flash(f'Помилка розрахунку: {e}', 'danger')
            
    return render_template('configurator.html', title='Підбір ПК', build=best_build)

@app.route('/save_build/<int:cpu_id>/<int:gpu_id>/<float:total_price>/<float:bottleneck>', methods=['POST'])
@login_required
def save_build(cpu_id, gpu_id, total_price, bottleneck):
    db.session.add(SavedBuild(total_price=total_price, bottleneck_score=bottleneck, user_id=current_user.id, cpu_id=cpu_id, gpu_id=gpu_id))
    db.session.commit()
    return redirect(url_for('profile'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', title='Кабінет', builds=SavedBuild.query.filter_by(user_id=current_user.id).all())

@app.route('/api/search')
def api_search():
    q = request.args.get('q', '').strip()
    if len(q) < 2:
        return jsonify([])
    
    results = Hardware.query.filter(Hardware.name.ilike(f'%{q}%')).limit(5).all()
    
    data = [{'id': item.id, 'name': item.name, 'category': item.category} for item in results]
    return jsonify(data)

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not admin_required(): return redirect(url_for('home'))
    
    cat = request.args.get('category')
    if cat:
        items = Hardware.query.filter_by(category=cat).all()
    else:
        items = Hardware.query.all()
        
    return render_template('admin_dashboard.html', items=items, current_category=cat)

@app.route('/admin/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if not admin_required(): return redirect(url_for('home'))
    if request.method == 'POST':
        name, cat, price, url, desc = request.form.get('name'), request.form.get('category'), float(request.form.get('price') or 0), request.form.get('url'), request.form.get('description')
        
        socket = request.form.get('socket') or None
        power_w_str = request.form.get('power_w')
        power_w = int(power_w_str) if power_w_str and power_w_str.strip() else None
        color = request.form.get('color') or None

        if url:
            ai_data = parse_product_data(url)
            if ai_data:
                name = ai_data.get('name') or name  # <--- Додано оновлення назви
                price = ai_data.get('price') or price
                desc = ai_data.get('desc') or desc
                socket = ai_data.get('socket') or socket
                power_w = ai_data.get('power_w') or power_w
                color = ai_data.get('color') or color
            
        db.session.add(Hardware(name=name, category=cat, price=price, url=url, description=desc, socket=socket, power_w=power_w, color=color))
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_product.html', item=None)

@app.route('/admin/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit_product(item_id):
    if not admin_required(): return redirect(url_for('home'))
    item = Hardware.query.get_or_404(item_id)
    if request.method == 'POST':
        item.name, item.category, item.price, item.url, item.description = request.form.get('name'), request.form.get('category'), float(request.form.get('price') or 0), request.form.get('url'), request.form.get('description')
        item.last_updated = datetime.now(timezone.utc)

        item.socket = request.form.get('socket') or None
        power_w_str = request.form.get('power_w')
        item.power_w = int(power_w_str) if power_w_str and power_w_str.strip() else None
        item.color = request.form.get('color') or None

        if request.form.get('auto_parse') and item.url:
            ai_data = parse_product_data(item.url)
            if ai_data:
                if ai_data.get('name'): item.name = ai_data.get('name')  # <--- Додано оновлення назви
                if ai_data.get('price'): item.price = ai_data.get('price')
                if ai_data.get('desc'): item.description = ai_data.get('desc')
                if ai_data.get('socket'): item.socket = ai_data.get('socket')
                if ai_data.get('power_w'): item.power_w = ai_data.get('power_w')
                if ai_data.get('color'): item.color = ai_data.get('color')
            
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_product.html', item=item)

@app.route('/admin/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_product(item_id):
    if not admin_required(): return redirect(url_for('home'))
    db.session.delete(Hardware.query.get_or_404(item_id))
    db.session.commit()
    return redirect(url_for('admin_dashboard'))