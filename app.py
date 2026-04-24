from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from config import Config
import random
import string
from datetime import datetime, timedelta
from functools import wraps
from sqlalchemy import func, desc
from extensions import db, login_manager
from forms import LoginForm, RegistrationForm, DishForm, ReviewForm

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = '请先登录以访问此页面。'

from models import User, Dish, NutritionInfo, Order, OrderItem, Review, KitchenStation, CallNumber, WeeklyMenu, Alert

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('您没有权限访问此页面。')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def generate_order_number():
    date_str = datetime.now().strftime('%Y%m%d')
    random_str = ''.join(random.choices(string.digits, k=4))
    return f"ORD{date_str}{random_str}"

def generate_pickup_code():
    return ''.join(random.choices(string.digits, k=6))

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('menu'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('用户名或密码错误')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('index')
        return redirect(next_page)
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        phone = form.phone.data
        if phone:
            phone = phone.strip()
            import re
            if not re.match(r'^1[3-9]\d{9}$', phone):
                flash('请输入有效的11位手机号')
                return render_template('register.html', form=form)
        
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在')
            return render_template('register.html', form=form)
        
        if User.query.filter_by(email=form.email.data).first():
            flash('邮箱已被注册')
            return render_template('register.html', form=form)
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            role=form.role.data,
            phone=phone if phone else None
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('注册成功！请登录。')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/menu')
@login_required
def menu():
    today = datetime.now()
    week_number = today.isocalendar()[1]
    day_of_week = today.weekday()
    
    weekly_menus = WeeklyMenu.query.filter_by(
        year=today.year,
        week_number=week_number,
        day_of_week=day_of_week
    ).all()
    
    dish_ids = [wm.dish_id for wm in weekly_menus]
    
    if dish_ids:
        dishes = Dish.query.filter(
            Dish.id.in_(dish_ids),
            Dish.is_available == True,
            Dish.stock > 0
        ).all()
    else:
        dishes = Dish.query.filter_by(is_available=True).filter(Dish.stock > 0).all()
    
    categories = {}
    for dish in dishes:
        if dish.category not in categories:
            categories[dish.category] = []
        categories[dish.category].append(dish)
    
    category_names = {
        'hot_dish': '热菜',
        'cold_dish': '凉菜',
        'soup': '汤品',
        'staple': '主食',
        'drink': '饮品',
        'dessert': '甜点'
    }
    
    return render_template('menu.html', categories=categories, category_names=category_names)

@app.route('/dish/<int:dish_id>')
@login_required
def dish_detail(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    reviews = Review.query.filter_by(dish_id=dish_id).order_by(desc(Review.created_at)).limit(10).all()
    return render_template('dish_detail.html', dish=dish, reviews=reviews)

@app.route('/cart')
@login_required
def cart():
    cart_items = current_user.get_cart_items()
    dishes = []
    total = current_user.get_cart_total()
    
    for item in cart_items:
        dishes.append({
            'dish': item.dish,
            'quantity': item.quantity,
            'subtotal': item.get_subtotal()
        })
    
    return render_template('cart.html', dishes=dishes, total=total)

@app.route('/cart/add/<int:dish_id>', methods=['POST'])
@login_required
def add_to_cart(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    
    if not dish.is_available:
        flash('该菜品已下架')
        return redirect(url_for('menu'))
    
    if dish.stock <= 0:
        flash('该菜品已售罄')
        return redirect(url_for('menu'))
    
    existing = current_user.cart_items.filter_by(dish_id=dish_id).first()
    if existing:
        if existing.quantity + 1 > dish.stock:
            flash(f'库存不足，最多只能购买 {dish.stock} 份')
            return redirect(url_for('menu'))
    
    current_user.add_to_cart(dish_id, 1)
    
    flash(f'已添加 {dish.name} 到购物车')
    return redirect(url_for('menu'))

@app.route('/cart/update/<int:dish_id>', methods=['POST'])
@login_required
def update_cart(dish_id):
    quantity = int(request.form.get('quantity', 1))
    
    if quantity <= 0:
        current_user.update_cart_item(dish_id, 0)
    else:
        dish = Dish.query.get(dish_id)
        if dish and quantity > dish.stock:
            flash(f'库存不足，最多只能购买 {dish.stock} 份')
            return redirect(url_for('cart'))
        current_user.update_cart_item(dish_id, quantity)
    
    return redirect(url_for('cart'))

@app.route('/cart/remove/<int:dish_id>')
@login_required
def remove_from_cart(dish_id):
    current_user.remove_from_cart(dish_id)
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    cart_items = current_user.get_cart_items()
    if not cart_items:
        flash('购物车为空')
        return redirect(url_for('menu'))
    
    total_amount = 0
    order_items = []
    floor = None
    window = None
    stock_errors = []
    
    for item in cart_items:
        dish = Dish.query.get(item.dish_id)
        if not dish:
            continue
        
        if not dish.is_available:
            stock_errors.append(f'{dish.name} 已下架')
            continue
        
        if dish.stock < item.quantity:
            stock_errors.append(f'{dish.name} 库存不足（仅剩 {dish.stock} 份）')
            continue
        
        subtotal = dish.price * item.quantity
        total_amount += subtotal
        
        order_items.append({
            'dish': dish,
            'quantity': item.quantity,
            'subtotal': subtotal
        })
        
        if floor is None:
            floor = dish.floor
            window = dish.window
    
    if stock_errors:
        for error in stock_errors:
            flash(error)
        return redirect(url_for('cart'))
    
    if not order_items:
        flash('没有可下单的商品')
        return redirect(url_for('cart'))
    
    order = Order(
        order_number=generate_order_number(),
        pickup_code=generate_pickup_code(),
        user_id=current_user.id,
        total_amount=total_amount,
        floor=floor or 1,
        window=window or 1,
        status=Config.ORDER_STATUS_PENDING
    )
    db.session.add(order)
    db.session.flush()
    
    for item in order_items:
        order_item = OrderItem(
            order_id=order.id,
            dish_id=item['dish'].id,
            quantity=item['quantity'],
            price=item['dish'].price,
            subtotal=item['subtotal']
        )
        db.session.add(order_item)
        
        item['dish'].stock -= item['quantity']
        if item['dish'].stock <= 0:
            item['dish'].is_available = False
    
    call_number = CallNumber(
        order_id=order.id,
        display_number=order.order_number[-4:],
        floor=order.floor,
        window=order.window
    )
    db.session.add(call_number)
    
    current_user.clear_cart()
    
    db.session.commit()
    
    flash(f'订单提交成功！取餐码：{order.pickup_code}')
    return redirect(url_for('order_detail', order_id=order.id))

@app.route('/order/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    
    if order.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限取消此订单')
        return redirect(url_for('orders'))
    
    if order.status not in [Config.ORDER_STATUS_PENDING, Config.ORDER_STATUS_PREPARING]:
        flash('只有待备餐或备餐中的订单可以取消')
        return redirect(url_for('order_detail', order_id=order_id))
    
    order_items = OrderItem.query.filter_by(order_id=order_id).all()
    for item in order_items:
        dish = Dish.query.get(item.dish_id)
        if dish:
            dish.stock += item.quantity
            if dish.stock > 0 and not dish.is_available:
                dish.is_available = True
    
    order.status = Config.ORDER_STATUS_CANCELLED
    
    if order.call_number:
        order.call_number.is_completed = True
    
    db.session.commit()
    
    flash(f'订单 {order.order_number} 已取消')
    return redirect(url_for('orders'))

@app.route('/orders')
@login_required
def orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(desc(Order.created_at)).all()
    return render_template('orders.html', orders=orders)

@app.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此订单')
        return redirect(url_for('orders'))
    
    order_items = OrderItem.query.filter_by(order_id=order_id).all()
    return render_template('order_detail.html', order=order, order_items=order_items)

@app.route('/order/<int:order_id>/review', methods=['GET', 'POST'])
@login_required
def review_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash('您没有权限评价此订单')
        return redirect(url_for('orders'))
    
    if order.status != Config.ORDER_STATUS_COMPLETED:
        flash('订单完成后才能评价')
        return redirect(url_for('order_detail', order_id=order_id))
    
    form = ReviewForm()
    order_items = OrderItem.query.filter_by(order_id=order_id).all()
    
    if request.method == 'POST':
        for item in order_items:
            rating = request.form.get(f'rating_{item.dish_id}')
            comment = request.form.get(f'comment_{item.dish_id}', '')
            
            if rating:
                existing_review = Review.query.filter_by(
                    order_id=order_id,
                    dish_id=item.dish_id,
                    user_id=current_user.id
                ).first()
                
                if not existing_review:
                    review = Review(
                        dish_id=item.dish_id,
                        user_id=current_user.id,
                        order_id=order_id,
                        rating=int(rating),
                        comment=comment
                    )
                    db.session.add(review)
                    
                    if int(rating) < 3:
                        dish = Dish.query.get(item.dish_id)
                        negative_count = dish.get_negative_review_count()
                        
                        if negative_count >= Config.MAX_NEGATIVE_REVIEWS:
                            alert = Alert(
                                dish_id=item.dish_id,
                                alert_type='negative_reviews',
                                message=f'菜品「{dish.name}」连续收到 {negative_count} 条差评，请及时处理。'
                            )
                            db.session.add(alert)
        
        db.session.commit()
        flash('评价提交成功！')
        return redirect(url_for('order_detail', order_id=order_id))
    
    return render_template('review_order.html', order=order, order_items=order_items)

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    today = datetime.now().date()
    today_orders = Order.query.filter(
        func.date(Order.created_at) == today
    ).count()
    
    total_revenue = db.session.query(
        func.sum(Order.total_amount)
    ).filter(
        func.date(Order.created_at) == today,
        Order.status != Config.ORDER_STATUS_CANCELLED
    ).scalar() or 0
    
    pending_orders = Order.query.filter_by(
        status=Config.ORDER_STATUS_PENDING
    ).count()
    
    preparing_orders = Order.query.filter_by(
        status=Config.ORDER_STATUS_PREPARING
    ).count()
    
    alerts = Alert.query.filter_by(is_read=False).order_by(desc(Alert.created_at)).limit(10).all()
    
    return render_template('admin/dashboard.html', 
                         today_orders=today_orders,
                         total_revenue=total_revenue,
                         pending_orders=pending_orders,
                         preparing_orders=preparing_orders,
                         alerts=alerts)

@app.route('/admin/dishes')
@login_required
@admin_required
def admin_dishes():
    dishes = Dish.query.order_by(Dish.created_at.desc()).all()
    return render_template('admin/dishes.html', dishes=dishes)

@app.route('/admin/dish/new', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_dish_new():
    form = DishForm()
    if form.validate_on_submit():
        dish = Dish(
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            category=form.category.data,
            stock=form.stock.data,
            floor=form.floor.data,
            window=form.window.data,
            is_available=form.is_available.data
        )
        db.session.add(dish)
        db.session.flush()
        
        nutrition = NutritionInfo(
            dish_id=dish.id,
            calories=form.calories.data,
            protein=form.protein.data,
            carbohydrates=form.carbohydrates.data,
            fat=form.fat.data,
            fiber=form.fiber.data,
            sodium=form.sodium.data
        )
        db.session.add(nutrition)
        db.session.commit()
        
        flash('菜品添加成功！')
        return redirect(url_for('admin_dishes'))
    
    return render_template('admin/dish_form.html', form=form, title='添加菜品')

@app.route('/admin/dish/<int:dish_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_dish_edit(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    form = DishForm(obj=dish)
    
    if dish.nutrition:
        form.calories.data = dish.nutrition.calories
        form.protein.data = dish.nutrition.protein
        form.carbohydrates.data = dish.nutrition.carbohydrates
        form.fat.data = dish.nutrition.fat
        form.fiber.data = dish.nutrition.fiber
        form.sodium.data = dish.nutrition.sodium
    
    if form.validate_on_submit():
        dish.name = form.name.data
        dish.description = form.description.data
        dish.price = form.price.data
        dish.category = form.category.data
        dish.stock = form.stock.data
        dish.floor = form.floor.data
        dish.window = form.window.data
        dish.is_available = form.is_available.data
        
        if dish.nutrition:
            dish.nutrition.calories = form.calories.data
            dish.nutrition.protein = form.protein.data
            dish.nutrition.carbohydrates = form.carbohydrates.data
            dish.nutrition.fat = form.fat.data
            dish.nutrition.fiber = form.fiber.data
            dish.nutrition.sodium = form.sodium.data
        else:
            nutrition = NutritionInfo(
                dish_id=dish.id,
                calories=form.calories.data,
                protein=form.protein.data,
                carbohydrates=form.carbohydrates.data,
                fat=form.fat.data,
                fiber=form.fiber.data,
                sodium=form.sodium.data
            )
            db.session.add(nutrition)
        
        db.session.flush()
        
        negative_count = dish.get_negative_review_count()
        if negative_count < Config.MAX_NEGATIVE_REVIEWS:
            related_alerts = Alert.query.filter_by(
                dish_id=dish.id,
                alert_type='negative_reviews',
                is_read=False
            ).all()
            for alert in related_alerts:
                alert.is_read = True
        
        db.session.commit()
        flash('菜品更新成功！')
        return redirect(url_for('admin_dishes'))
    
    return render_template('admin/dish_form.html', form=form, title='编辑菜品')

@app.route('/admin/dish/<int:dish_id>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_dish_toggle(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    dish.is_available = not dish.is_available
    db.session.commit()
    flash(f'菜品已{"上架" if dish.is_available else "下架"}')
    return redirect(url_for('admin_dishes'))

@app.route('/admin/orders')
@login_required
@admin_required
def admin_orders():
    orders = Order.query.order_by(desc(Order.created_at)).limit(50).all()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/alerts')
@login_required
@admin_required
def admin_alerts():
    alerts = Alert.query.order_by(desc(Alert.created_at)).all()
    return render_template('admin/alerts.html', alerts=alerts)

@app.route('/admin/alert/<int:alert_id>/read', methods=['POST'])
@login_required
@admin_required
def admin_alert_read(alert_id):
    alert = Alert.query.get_or_404(alert_id)
    alert.is_read = True
    db.session.commit()
    return redirect(url_for('admin_alerts'))

@app.route('/kitchen')
@login_required
def kitchen():
    if not current_user.is_admin():
        flash('您没有权限访问此页面')
        return redirect(url_for('index'))
    
    kitchen_stations = KitchenStation.query.filter_by(is_active=True).all()
    
    orders_by_station = {}
    for station in kitchen_stations:
        key = f"{station.floor}-{station.window}"
        orders_by_station[key] = {
            'station': station,
            'pending': Order.query.filter_by(
                floor=station.floor,
                window=station.window,
                status=Config.ORDER_STATUS_PENDING
            ).order_by(Order.created_at).all(),
            'preparing': Order.query.filter_by(
                floor=station.floor,
                window=station.window,
                status=Config.ORDER_STATUS_PREPARING
            ).order_by(Order.created_at).all()
        }
    
    return render_template('kitchen.html', orders_by_station=orders_by_station)

@app.route('/kitchen/order/<int:order_id>/prepare', methods=['POST'])
@login_required
def kitchen_prepare(order_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作')
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    order.status = Config.ORDER_STATUS_PREPARING
    db.session.commit()
    
    flash(f'订单 {order.order_number} 开始备餐')
    return redirect(url_for('kitchen'))

@app.route('/kitchen/order/<int:order_id>/ready', methods=['POST'])
@login_required
def kitchen_ready(order_id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作')
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    order.status = Config.ORDER_STATUS_READY
    
    if order.call_number:
        order.call_number.is_called = True
        order.call_number.called_at = datetime.now()
    
    db.session.commit()
    
    flash(f'订单 {order.order_number} 已完成备餐，请叫号')
    return redirect(url_for('kitchen'))

@app.route('/display')
def display():
    kitchen_stations = KitchenStation.query.filter_by(is_active=True).all()
    
    display_data = {}
    for station in kitchen_stations:
        key = f"{station.floor}-{station.window}"
        ready_numbers = CallNumber.query.filter_by(
            floor=station.floor,
            window=station.window,
            is_called=True,
            is_completed=False
        ).order_by(CallNumber.called_at).limit(5).all()
        
        display_data[key] = {
            'station': station,
            'ready_numbers': ready_numbers
        }
    
    return render_template('display.html', display_data=display_data)

@app.route('/api/display')
def api_display():
    kitchen_stations = KitchenStation.query.filter_by(is_active=True).all()
    
    stations_data = []
    for station in kitchen_stations:
        ready_numbers = CallNumber.query.filter_by(
            floor=station.floor,
            window=station.window,
            is_called=True,
            is_completed=False
        ).order_by(CallNumber.called_at).limit(5).all()
        
        numbers_list = []
        for num in ready_numbers:
            numbers_list.append({
                'display_number': num.display_number,
                'called_at': num.called_at.isoformat() if num.called_at else None
            })
        
        stations_data.append({
            'floor': station.floor,
            'window': station.window,
            'name': station.name if station.name else f"{station.floor}楼-{station.window}号窗口",
            'ready_numbers': numbers_list
        })
    
    return jsonify({
        'success': True,
        'timestamp': datetime.now().isoformat(),
        'stations': stations_data
    })

@app.route('/verify', methods=['GET', 'POST'])
@login_required
def verify():
    if not current_user.is_admin():
        flash('您没有权限访问此页面')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        pickup_code = request.form.get('pickup_code')
        if not pickup_code:
            flash('请输入取餐码')
            return redirect(url_for('verify'))
        
        order = Order.query.filter_by(pickup_code=pickup_code).first()
        if not order:
            flash('取餐码无效')
            return redirect(url_for('verify'))
        
        if order.status != Config.ORDER_STATUS_READY:
            flash(f'订单状态异常，当前状态：{order.status}')
            return redirect(url_for('verify'))
        
        order.status = Config.ORDER_STATUS_COMPLETED
        if order.call_number:
            order.call_number.is_completed = True
        db.session.commit()
        
        flash(f'核销成功！订单号：{order.order_number}')
        return redirect(url_for('verify'))
    
    return render_template('verify.html')

@app.route('/admin/weekly-menu')
@login_required
@admin_required
def admin_weekly_menu():
    today = datetime.now()
    week_number = request.args.get('week', today.isocalendar()[1], type=int)
    year = request.args.get('year', today.year, type=int)
    
    weekly_menus = WeeklyMenu.query.filter_by(
        year=year,
        week_number=week_number
    ).all()
    
    menu_by_day = {}
    for menu in weekly_menus:
        if menu.day_of_week not in menu_by_day:
            menu_by_day[menu.day_of_week] = []
        menu_by_day[menu.day_of_week].append(menu)
    
    dishes = Dish.query.filter_by(is_available=True).all()
    
    day_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    
    return render_template('admin/weekly_menu.html',
                         menu_by_day=menu_by_day,
                         dishes=dishes,
                         week_number=week_number,
                         year=year,
                         day_names=day_names)

@app.route('/admin/weekly-menu/add', methods=['POST'])
@login_required
@admin_required
def admin_weekly_menu_add():
    dish_id = request.form.get('dish_id')
    day_of_week = request.form.get('day_of_week', type=int)
    meal_type = request.form.get('meal_type', 'lunch')
    week_number = request.form.get('week_number', type=int)
    year = request.form.get('year', type=int)
    
    existing = WeeklyMenu.query.filter_by(
        year=year,
        week_number=week_number,
        day_of_week=day_of_week,
        dish_id=dish_id,
        meal_type=meal_type
    ).first()
    
    if not existing:
        menu = WeeklyMenu(
            year=year,
            week_number=week_number,
            day_of_week=day_of_week,
            dish_id=dish_id,
            meal_type=meal_type
        )
        db.session.add(menu)
        db.session.commit()
        flash('菜品已添加到周菜单')
    
    return redirect(url_for('admin_weekly_menu', week=week_number, year=year))

@app.route('/admin/weekly-menu/<int:menu_id>/remove', methods=['POST'])
@login_required
@admin_required
def admin_weekly_menu_remove(menu_id):
    menu = WeeklyMenu.query.get_or_404(menu_id)
    week_number = menu.week_number
    year = menu.year
    db.session.delete(menu)
    db.session.commit()
    flash('菜品已从周菜单移除')
    return redirect(url_for('admin_weekly_menu', week=week_number, year=year))

with app.app_context():
    db.create_all()
    
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@canteen.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('管理员账户已创建: admin/admin123')
    
    if not KitchenStation.query.first():
        stations = [
            KitchenStation(floor=1, window=1, name='1楼-1号窗口'),
            KitchenStation(floor=1, window=2, name='1楼-2号窗口'),
            KitchenStation(floor=2, window=1, name='2楼-1号窗口'),
        ]
        for station in stations:
            db.session.add(station)
        db.session.commit()
        print('示例后厨站点已创建')

if __name__ == '__main__':
    app.run(debug=True, port=8000)
