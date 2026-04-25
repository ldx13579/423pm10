from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), default='student')
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    orders = db.relationship('Order', backref='user', lazy='dynamic')
    reviews = db.relationship('Review', backref='user', lazy='dynamic')
    cart_items = db.relationship('Cart', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_student(self):
        return self.role == 'student'
    
    def is_staff(self):
        return self.role == 'staff'
    
    def get_cart_items(self):
        return self.cart_items.all()
    
    def get_cart_total(self):
        total = 0
        for item in self.cart_items:
            total += item.dish.price * item.quantity
        return total
    
    def add_to_cart(self, dish_id, quantity=1):
        existing = self.cart_items.filter_by(dish_id=dish_id).first()
        if existing:
            existing.quantity += quantity
        else:
            cart_item = Cart(user_id=self.id, dish_id=dish_id, quantity=quantity)
            db.session.add(cart_item)
        db.session.commit()
    
    def update_cart_item(self, dish_id, quantity):
        item = self.cart_items.filter_by(dish_id=dish_id).first()
        if item:
            if quantity <= 0:
                db.session.delete(item)
            else:
                item.quantity = quantity
            db.session.commit()
    
    def remove_from_cart(self, dish_id):
        item = self.cart_items.filter_by(dish_id=dish_id).first()
        if item:
            db.session.delete(item)
            db.session.commit()
    
    def clear_cart(self):
        for item in self.cart_items:
            db.session.delete(item)
        db.session.commit()
    
    def merge_session_cart(self, session_cart):
        if session_cart:
            for dish_id, quantity in session_cart.items():
                self.add_to_cart(int(dish_id), quantity)

class Dish(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200))
    category = db.Column(db.String(50))
    stock = db.Column(db.Integer, default=0)
    is_available = db.Column(db.Boolean, default=True)
    floor = db.Column(db.Integer, default=1)
    window = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    nutrition = db.relationship('NutritionInfo', backref='dish', uselist=False, lazy=True)
    order_items = db.relationship('OrderItem', backref='dish', lazy='dynamic')
    reviews = db.relationship('Review', backref='dish', lazy='dynamic')
    
    def get_average_rating(self):
        reviews = self.reviews.all()
        if not reviews:
            return 0
        return sum(review.rating for review in reviews) / len(reviews)
    
    def get_negative_review_count(self):
        from config import Config
        return self.reviews.filter(Review.rating < 3).count()

class NutritionInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    calories = db.Column(db.Float, default=0)
    protein = db.Column(db.Float, default=0)
    carbohydrates = db.Column(db.Float, default=0)
    fat = db.Column(db.Float, default=0)
    fiber = db.Column(db.Float, default=0)
    sodium = db.Column(db.Float, default=0)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    pickup_code = db.Column(db.String(6), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')
    total_amount = db.Column(db.Float, nullable=False)
    floor = db.Column(db.Integer, default=1)
    window = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    order_items = db.relationship('OrderItem', backref='order', lazy='dynamic', cascade='all, delete-orphan')
    call_number = db.relationship('CallNumber', backref='order', uselist=False, lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    price = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    dish = db.relationship('Dish', backref='cart_items')
    
    __table_args__ = (db.UniqueConstraint('user_id', 'dish_id'),)
    
    def get_subtotal(self):
        return self.dish.price * self.quantity

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'))
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class KitchenStation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    floor = db.Column(db.Integer, nullable=False)
    window = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    
    __table_args__ = (db.UniqueConstraint('floor', 'window'),)

class CallNumber(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    display_number = db.Column(db.String(20), nullable=False)
    floor = db.Column(db.Integer, nullable=False)
    window = db.Column(db.Integer, nullable=False)
    is_called = db.Column(db.Boolean, default=False)
    is_completed = db.Column(db.Boolean, default=False)
    called_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class WeeklyMenu(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    week_number = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    meal_type = db.Column(db.String(20), default='lunch')
    
    dish = db.relationship('Dish', backref='weekly_menus')

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    dish = db.relationship('Dish', backref='alerts')

ALLERGEN_TYPES = [
    ('peanut', '花生'),
    ('nut', '坚果'),
    ('milk', '乳制品'),
    ('egg', '蛋类'),
    ('wheat', '小麦'),
    ('soy', '大豆'),
    ('fish', '鱼类'),
    ('shellfish', '甲壳类'),
    ('spicy', '辛辣'),
    ('pork', '猪肉'),
    ('beef', '牛肉'),
    ('mutton', '羊肉'),
    ('seafood', '海鲜'),
]

DIETARY_TYPES = [
    ('normal', '正常饮食'),
    ('vegetarian', '素食'),
    ('vegan', '纯素'),
    ('halal', '清真'),
    ('low_salt', '低盐'),
    ('low_sugar', '低糖'),
    ('low_fat', '低脂'),
    ('high_protein', '高蛋白'),
]

class UserPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    dietary_type = db.Column(db.String(50), default='normal')
    allergens = db.Column(db.Text)
    spice_level = db.Column(db.Integer, default=2)
    favorite_categories = db.Column(db.Text)
    daily_calories_goal = db.Column(db.Integer, default=2000)
    protein_goal = db.Column(db.Float, default=60.0)
    carbs_goal = db.Column(db.Float, default=250.0)
    fat_goal = db.Column(db.Float, default=65.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref=db.backref('preference', uselist=False))
    
    def get_allergens_list(self):
        if self.allergens:
            return self.allergens.split(',')
        return []
    
    def set_allergens_list(self, allergens_list):
        if allergens_list:
            self.allergens = ','.join(allergens_list)
        else:
            self.allergens = None
    
    def get_favorite_categories_list(self):
        if self.favorite_categories:
            return self.favorite_categories.split(',')
        return []
    
    def set_favorite_categories_list(self, categories):
        if categories:
            self.favorite_categories = ','.join(categories)
        else:
            self.favorite_categories = None

class DishAllergen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    allergen_type = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    dish = db.relationship('Dish', backref='allergens')
    
    __table_args__ = (db.UniqueConstraint('dish_id', 'allergen_type'),)

class GroupOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_code = db.Column(db.String(10), unique=True, nullable=False)
    group_name = db.Column(db.String(100), nullable=False)
    group_type = db.Column(db.String(20), default='department')
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='open')
    floor = db.Column(db.Integer, default=1)
    window = db.Column(db.Integer, default=1)
    deadline = db.Column(db.DateTime)
    total_amount = db.Column(db.Float, default=0.0)
    pickup_code = db.Column(db.String(6), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    creator = db.relationship('User', backref='created_group_orders')
    members = db.relationship('GroupOrderMember', backref='group_order', lazy='dynamic', cascade='all, delete-orphan')
    
    def calculate_total(self):
        total = 0.0
        for member in self.members:
            for item in member.items:
                total += item.subtotal
        self.total_amount = total
        return total
    
    def is_owner(self, user_id):
        return self.creator_id == user_id
    
    def is_joinable(self):
        if self.status != 'open':
            return False
        if self.deadline and datetime.utcnow() > self.deadline:
            return False
        return True

class GroupOrderMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_order_id = db.Column(db.Integer, db.ForeignKey('group_order.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    member_name = db.Column(db.String(64))
    is_paid = db.Column(db.Boolean, default=False)
    amount = db.Column(db.Float, default=0.0)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='group_memberships')
    items = db.relationship('GroupOrderItem', backref='member', lazy='dynamic', cascade='all, delete-orphan')
    
    __table_args__ = (db.UniqueConstraint('group_order_id', 'user_id'),)
    
    def calculate_amount(self):
        total = 0.0
        for item in self.items:
            total += item.subtotal
        self.amount = total
        return total

class GroupOrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_member_id = db.Column(db.Integer, db.ForeignKey('group_order_member.id'), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    price = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)
    
    dish = db.relationship('Dish')
