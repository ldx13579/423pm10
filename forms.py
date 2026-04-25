import re
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, IntegerField, FloatField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp, ValidationError

def validate_phone(form, field):
    if field.data:
        phone = field.data.strip()
        if not re.match(r'^1[3-9]\d{9}$', phone):
            raise ValidationError('请输入有效的11位手机号')

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class RegistrationForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=4, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('身份', choices=[('student', '学生'), ('staff', '职工')], validators=[DataRequired()])
    phone = StringField('手机号', validators=[Optional(), validate_phone])
    submit = SubmitField('注册')

class DishForm(FlaskForm):
    name = StringField('菜品名称', validators=[DataRequired()])
    description = TextAreaField('描述')
    price = FloatField('价格', validators=[DataRequired(), NumberRange(min=0)])
    category = SelectField('分类', choices=[
        ('hot_dish', '热菜'), ('cold_dish', '凉菜'), 
        ('soup', '汤品'), ('staple', '主食'), 
        ('drink', '饮品'), ('dessert', '甜点')
    ], validators=[DataRequired()])
    stock = IntegerField('库存量', validators=[DataRequired(), NumberRange(min=0)])
    floor = IntegerField('楼层', validators=[DataRequired(), NumberRange(min=1)])
    window = IntegerField('窗口', validators=[DataRequired(), NumberRange(min=1)])
    is_available = BooleanField('是否上架', default=True)
    calories = FloatField('卡路里(kcal)', default=0)
    protein = FloatField('蛋白质(g)', default=0)
    carbohydrates = FloatField('碳水化合物(g)', default=0)
    fat = FloatField('脂肪(g)', default=0)
    fiber = FloatField('膳食纤维(g)', default=0)
    sodium = FloatField('钠(mg)', default=0)
    submit = SubmitField('保存')

class ReviewForm(FlaskForm):
    rating = SelectField('评分', choices=[
        (1, '1星'), (2, '2星'), (3, '3星'), (4, '4星'), (5, '5星')
    ], coerce=int, validators=[DataRequired()])
    comment = TextAreaField('评价内容', validators=[Length(max=500)])
    submit = SubmitField('提交评价')

class UserPreferenceForm(FlaskForm):
    dietary_type = SelectField('饮食类型', choices=[
        ('normal', '正常饮食'),
        ('vegetarian', '素食'),
        ('vegan', '纯素'),
        ('halal', '清真'),
        ('low_salt', '低盐'),
        ('low_sugar', '低糖'),
        ('low_fat', '低脂'),
        ('high_protein', '高蛋白'),
    ], validators=[DataRequired()])
    
    spice_level = SelectField('辣味偏好', choices=[
        (1, '不辣'),
        (2, '微辣'),
        (3, '中辣'),
        (4, '特辣'),
    ], coerce=int, validators=[DataRequired()])
    
    allergens = SelectField('过敏原/忌口', choices=[
        ('peanut', '花生'),
        ('nut', '坚果'),
        ('milk', '乳制品'),
        ('egg', '蛋类'),
        ('wheat', '小麦'),
        ('soy', '大豆'),
        ('fish', '鱼类'),
        ('shellfish', '甲壳类'),
        ('pork', '猪肉'),
        ('beef', '牛肉'),
        ('mutton', '羊肉'),
        ('seafood', '海鲜'),
    ], validate_choice=False, multiple=True)
    
    daily_calories_goal = IntegerField('每日热量目标(kcal)', validators=[NumberRange(min=1000, max=5000)], default=2000)
    protein_goal = FloatField('蛋白质目标(g)', validators=[NumberRange(min=0)], default=60.0)
    carbs_goal = FloatField('碳水化合物目标(g)', validators=[NumberRange(min=0)], default=250.0)
    fat_goal = FloatField('脂肪目标(g)', validators=[NumberRange(min=0)], default=65.0)
    
    submit = SubmitField('保存设置')

class GroupOrderForm(FlaskForm):
    group_name = StringField('团体名称', validators=[DataRequired(), Length(max=100)])
    group_type = SelectField('团体类型', choices=[
        ('department', '部门'),
        ('class', '班级'),
        ('team', '团队'),
        ('family', '家庭'),
        ('other', '其他'),
    ], validators=[DataRequired()])
    floor = IntegerField('取餐楼层', validators=[DataRequired(), NumberRange(min=1)], default=1)
    window = IntegerField('取餐窗口', validators=[DataRequired(), NumberRange(min=1)], default=1)
    deadline_hours = IntegerField('截止时间(小时后)', validators=[NumberRange(min=1, max=24)], default=2)
    submit = SubmitField('创建团体订单')

class JoinGroupOrderForm(FlaskForm):
    group_code = StringField('团体订单码', validators=[DataRequired(), Length(max=10)])
    submit = SubmitField('加入团体订单')

class AllergenForm(FlaskForm):
    allergen_type = SelectField('过敏原类型', choices=[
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
    ], validators=[DataRequired()])
    submit = SubmitField('添加')
