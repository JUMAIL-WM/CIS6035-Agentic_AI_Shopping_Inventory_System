
from fastapi import FastAPI, HTTPException
from app.db import get_connection
from fastapi.middleware.cors import CORSMiddleware
from app.ai_service import generate_ai_response
from app.schemas import ChatRequest

app = FastAPI(
    title="Agentic AI Shopping System",
    version="1.0.0",
    description="Agentic AI-Driven Interactive Shopping and Inventory Inquiry System"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------
# HOME
# -----------------------------------

@app.get("/")
def home():
    return {
        "status": "success",
        "message": "Agentic AI Shopping System API is running!"
    }


# -----------------------------------
# HEALTH CHECK
# -----------------------------------

@app.get("/health")
def health():
    return {"status": "healthy"}


# -----------------------------------
# DATABASE CONNECTION TEST
# -----------------------------------

@app.get("/test-db")
def test_database():
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        cursor.close()
        connection.close()

        return {
            "status": "success",
            "database": result[0],
            "message": "Database connected successfully!"
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# GET ALL PRODUCTS
# -----------------------------------

@app.get("/products")
def get_products():
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                p.id,
                p.product_code,
                p.name,
                c.name AS category,
                p.description,
                p.price,
                p.specifications,
                i.quantity,
                CASE
                    WHEN i.quantity > 0 THEN 'In Stock'
                    ELSE 'Out of Stock'
                END AS availability
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN inventory i ON p.id = i.product_id
        """

        cursor.execute(query)
        products = cursor.fetchall()

        cursor.close()
        connection.close()

        return {
            "status": "success",
            "total_products": len(products),
            "products": products
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# SEARCH PRODUCTS
# -----------------------------------

@app.get("/products/search")
def search_products(keyword: str, max_price: float = None):
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                p.id,
                p.name,
                c.name AS category,
                p.description,
                p.price,
                p.specifications,
                i.quantity,
                CASE
                    WHEN i.quantity > 0 THEN 'In Stock'
                    ELSE 'Out of Stock'
                END AS availability
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN inventory i ON p.id = i.product_id
            WHERE (
                p.name LIKE %s
                OR p.description LIKE %s
                OR c.name LIKE %s
            )
        """

        params = [
            f"%{keyword}%",
            f"%{keyword}%",
            f"%{keyword}%"
        ]

        if max_price is not None:
            query += " AND p.price <= %s"
            params.append(max_price)

        cursor.execute(query, params)
        results = cursor.fetchall()

        cursor.close()
        connection.close()

        return {
            "status": "success",
            "keyword": keyword,
            "total_results": len(results),
            "products": results
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# CHECK INVENTORY
# -----------------------------------

@app.get("/inventory/{product_id}")
def check_inventory(product_id: int):
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                p.id AS product_id,
                p.name AS product_name,
                i.quantity,
                CASE
                    WHEN i.quantity > 0 THEN 'In Stock'
                    ELSE 'Out of Stock'
                END AS availability
            FROM products p
            JOIN inventory i ON p.id = i.product_id
            WHERE p.id = %s
        """

        cursor.execute(query, (product_id,))
        result = cursor.fetchone()

        cursor.close()
        connection.close()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return {
            "status": "success",
            "inventory": result
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# PRODUCT RECOMMENDATIONS
# -----------------------------------

@app.get("/recommendations")
def recommend_products(
    max_price: float,
    category: str = None
):
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                p.id,
                p.name,
                c.name AS category,
                p.description,
                p.price,
                p.specifications,
                i.quantity
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN inventory i ON p.id = i.product_id
            WHERE p.price <= %s
            AND i.quantity > 0
        """

        params = [max_price]

        if category:
            query += " AND c.name = %s"
            params.append(category)

        query += " ORDER BY p.price ASC"

        cursor.execute(query, params)
        results = cursor.fetchall()

        cursor.close()
        connection.close()

        return {
            "status": "success",
            "budget": max_price,
            "total_recommendations": len(results),
            "recommendations": results
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# COMPARE PRODUCTS
# -----------------------------------

@app.get("/products/compare")
def compare_products(product_id_1: int, product_id_2: int):

    if product_id_1 == product_id_2:
        raise HTTPException(
            status_code=400,
            detail="Please select two different products"
        )

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                p.id,
                p.name,
                c.name AS category,
                p.price,
                p.specifications,
                i.quantity,
                CASE
                    WHEN i.quantity > 0 THEN 'In Stock'
                    ELSE 'Out of Stock'
                END AS availability
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN inventory i ON p.id = i.product_id
            WHERE p.id IN (%s, %s)
        """

        cursor.execute(
            query,
            (product_id_1, product_id_2)
        )

        products = cursor.fetchall()

        cursor.close()
        connection.close()

        if len(products) != 2:
            raise HTTPException(
                status_code=404,
                detail="One or both products were not found"
            )

        cheaper_product = min(
            products,
            key=lambda product: product["price"]
        )

        return {
            "status": "success",
            "comparison": products,
            "cheaper_product": cheaper_product["name"],
            "price_difference": abs(
                products[0]["price"] - products[1]["price"]
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# -----------------------------------
# AI CHAT - OLLAMA LLM
# -----------------------------------

@app.post("/chat")
def chat_with_ai(request: ChatRequest):
    try:
        ai_reply = generate_ai_response(request.message)

        return {
            "status": "success",
            "user_message": request.message,
            "ai_response": ai_reply
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
