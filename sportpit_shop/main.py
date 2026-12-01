from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from datetime import datetime

from database import Session, engine, Base
from models import User, Category, Product, CartItem, Order, OrderItem
from schemas import ProductCreate

app = FastAPI()

Base.metadata.create_all(bind=engine)

app.mount("/static", StaticFiles(directory="static"), name="static")

USER_ID = 1




with Session() as session:

    if not session.get(User, USER_ID):
        session.add(User(id=USER_ID, username="Покупатель"))

    if not session.execute(select(Category)).scalars().first():
        session.add_all([
            Category(name="Протеины"),
            Category(name="Креатин"),
            Category(name="Витамины")
        ])
        session.commit()

    categories = session.execute(select(Category)).scalars().all()

    if not session.execute(select(Product)).scalars().first():
        session.add_all([
            Product(name="Whey Protein", price=2990, stock=20, category_id=categories[0].id),
            Product(name="Creatine", price=1490, stock=15, category_id=categories[1].id),
            Product(name="Vitamins", price=990, stock=30, category_id=categories[2].id)
        ])

    session.commit()




@app.get("/", response_class=HTMLResponse)
def home():

    with open("templates/index.html", encoding="utf-8") as file:
        page = file.read()

    with Session() as session:

        products = session.execute(select(Product)).scalars().all()

        html = ""

        for product in products:
            html += f"""
            <div class="product-card">
                <h3>{product.name}</h3>
                <p>{product.price} ₽</p>
                <p>Осталось: {product.stock}</p>
                <form action="/cart" method="post">
                    <input type="hidden" name="product_id" value="{product.id}">
                    <button class="button button-dark">В корзину</button>
                </form>
            </div>
            """

        page = page.replace("ТОВАРЫ_ЗДЕСЬ", html)

    return page




@app.get("/products", tags=["products"])
def get_products():

    with Session() as session:
        result = session.execute(select(Product))
        data = result.scalars().all()

    return data




@app.post("/products", tags=["products"])
def create_product(product: ProductCreate):

    with Session() as session:

        item = Product(
            name=product.name,
            price=product.price,
            stock=product.stock,
            category_id=product.category_id
        )

        session.add(item)
        session.commit()

    return {"message": "Товар добавлен"}




@app.post("/cart")
def add_cart(product_id: int = Form(...)):

    with Session() as session:

        item = session.execute(
            select(CartItem).where(
                CartItem.user_id == USER_ID,
                CartItem.product_id == product_id
            )
        ).scalars().first()

        if item:
            item.qty += 1
        else:
            session.add(CartItem(
                user_id=USER_ID,
                product_id=product_id,
                qty=1
            ))

        session.commit()

    return RedirectResponse("/cart", status_code=303)




@app.get("/cart", response_class=HTMLResponse)
def basket():

    with open("templates/cart.html", encoding="utf-8") as file:
        page = file.read()

    with Session() as session:

        items = session.execute(
            select(CartItem).where(CartItem.user_id == USER_ID)
        ).scalars().all()

        html = ""
        total = 0

        for item in items:

            total += item.product.price * item.qty

            html += f"""
            <div class="cart-item">
                <h3>{item.product.name}</h3>
                <p>Количество: {item.qty}</p>
                <p>Цена: {item.product.price} ₽</p>
            </div>
            """

        if items:
            html += f"""
            <h2>Итого: {total} ₽</h2>
            <form action="/buy" method="post">
                <button class="button button-dark">Оформить заказ</button>
            </form>
            """
        else:
            html = "<h2>Корзина пуста</h2>"

        page = page.replace("КОРЗИНА_ЗДЕСЬ", html)
        page = page.replace("СООБЩЕНИЕ_ЗДЕСЬ", "")

    return page




@app.post("/buy")
def buy():

    with Session() as session:

        items = session.execute(
            select(CartItem).where(CartItem.user_id == USER_ID)
        ).scalars().all()

        if not items:
            return RedirectResponse("/cart", status_code=303)

        total = 0

        for item in items:
            if item.qty > item.product.stock:
                return RedirectResponse("/cart", status_code=303)

            total += item.product.price * item.qty

        order = Order(
            user_id=USER_ID,
            date=datetime.now(),
            total=total,
            status="Новый"
        )

        session.add(order)
        session.commit()
        session.refresh(order)

        for item in items:

            session.add(OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                qty=item.qty,
                price=item.product.price
            ))

            item.product.stock -= item.qty
            session.delete(item)

        session.commit()

    return RedirectResponse("/orders", status_code=303)




@app.get("/orders", response_class=HTMLResponse)
def orders():

    with open("templates/orders.html", encoding="utf-8") as file:
        page = file.read()

    with Session() as session:

        result = session.execute(
            select(Order).where(Order.user_id == USER_ID)
        )

        data = result.scalars().all()

        html = ""

        for order in data:

            html += f"""
            <div class="order-card">
                <h2>Заказ №{order.id}</h2>
                <p>Дата: {order.date}</p>
                <p>Сумма: {order.total} ₽</p>
                <p>Статус: {order.status}</p>
            </div>
            """

        if not data:
            html = "<h2>Заказов пока нет</h2>"

        page = page.replace("ЗАКАЗЫ_ЗДЕСЬ", html)
        page = page.replace("СООБЩЕНИЕ_ЗДЕСЬ", "")

    return page




@app.get("/admin", response_class=HTMLResponse)
def admin():

    with open("templates/admin.html", encoding="utf-8") as file:
        page = file.read()

    with Session() as session:

        products = session.execute(select(Product)).scalars().all()
        categories = session.execute(select(Category)).scalars().all()

        html = ""
        category_html = ""

        for product in products:
            html += f"""
            <tr>
                <td>{product.name}</td>
                <td>{product.category.name}</td>
                <td>{product.price} ₽</td>
                <td>{product.stock}</td>
            </tr>
            """

        for category in categories:
            category_html += f"""
            <option value="{category.id}">
                {category.name}
            </option>
            """

        page = page.replace("ТОВАРЫ_ЗДЕСЬ", html)
        page = page.replace("КАТЕГОРИИ_ЗДЕСЬ", category_html)
        page = page.replace("КОЛИЧЕСТВО_ТОВАРОВ", str(len(products)))
        page = page.replace("СООБЩЕНИЕ_ЗДЕСЬ", "")

    return page




@app.post("/admin/products")
def add_product(
    name: str = Form(...),
    price: float = Form(...),
    stock: int = Form(...),
    category_id: int = Form(...)
):

    with Session() as session:

        product = Product(
            name=name,
            price=price,
            stock=stock,
            category_id=category_id
        )

        session.add(product)
        session.commit()

    return RedirectResponse("/admin", status_code=303)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)