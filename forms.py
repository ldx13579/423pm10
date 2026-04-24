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
