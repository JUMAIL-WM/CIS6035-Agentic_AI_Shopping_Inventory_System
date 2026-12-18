
import ollama
import json

from app.db import get_connection

MODEL_NAME = "llama3.2:3b"


# ==========================================
# DATABASE PRODUCT SEARCH TOOL
# ==========================================

def search_products(
    keyword: str = "",
    max_price: float = None,
    category: str = None
):
    connection = get_connection()

    try:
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
            WHERE 1=1
        """

        params = []

        if keyword:
            query += """
                AND (
                    p.name LIKE %s
                    OR p.description LIKE %s
                    OR c.name LIKE %s
                )
            """
            search_term = f"%{keyword}%"
            params.extend([
                search_term,
                search_term,
                search_term
            ])

        if max_price is not None:
            query += " AND p.price <= %s"
            params.append(max_price)

        if category:
            query += " AND c.name = %s"
            params.append(category)

        query += " ORDER BY p.price ASC"

        cursor.execute(query, tuple(params))
        products = cursor.fetchall()

        cursor.close()

        return products

    finally:
        connection.close()


# ==========================================
# INVENTORY CHECK TOOL
# ==========================================

def check_inventory(product_id: int):

    connection = get_connection()

    try:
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

        if result is None:
            return {
                "status": "error",
                "message": "Product not found"
            }

        return {
            "status": "success",
            "inventory": result
        }

    finally:
        connection.close()


# ==========================================
# PRODUCT COMPARISON TOOL
# ==========================================

def compare_products(product_id_1: int, product_id_2: int):

    connection = get_connection()

    try:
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

        if len(products) != 2:
            return {
                "status": "error",
                "message": "One or both products were not found"
            }

        cheaper = min(products, key=lambda item: float(item["price"]))

        return {
            "status": "success",
            "products": products,
            "cheaper_product": cheaper["name"],
            "price_difference": abs(
                float(products[0]["price"])
                - float(products[1]["price"])
            )
        }

    finally:
        connection.close()


# ==========================================
# AVAILABLE AI TOOLS
# ==========================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": (
                "Search products in the MySQL product database "
                "using a keyword, category and optional maximum price."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Product keyword"
                    },
                    "max_price": {
                        "type": "number",
                        "description": "Maximum product price"
                    },
                    "category": {
                        "type": "string",
                        "description": "Product category"
                    }
                },
                "required": ["keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": (
                "Check the actual inventory quantity and availability "
                "of a product using its database ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "Product ID"
                    }
                },
                "required": ["product_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_products",
            "description": (
                "Compare two products using their database IDs, "
                "including prices, specifications and stock."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id_1": {
                        "type": "integer"
                    },
                    "product_id_2": {
                        "type": "integer"
                    }
                },
                "required": [
                    "product_id_1",
                    "product_id_2"
                ]
            }
        }
    }
]


# ==========================================
# TOOL EXECUTION
# ==========================================

def execute_tool(tool_name: str, arguments: dict):

    available_functions = {
        "search_products": search_products,
        "check_inventory": check_inventory,
        "compare_products": compare_products
    }

    function = available_functions.get(tool_name)

    if function is None:
        return {
            "status": "error",
            "message": "Unknown tool requested"
        }

    try:
        result = function(**arguments)

        return {
            "status": "success",
            "result": result
        }

    except Exception as error:
        return {
            "status": "error",
            "message": str(error)
        }


# ==========================================
# AGENTIC AI CHAT FUNCTION
# ==========================================

def generate_ai_response(message: str) -> str:

    try:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are an intelligent Agentic AI shopping assistant. "
                    "Understand the customer's request and select the "
                    "appropriate database tools. "
                    "Use search_products to find products. "
                    "Use check_inventory to verify product stock. "
                    "Use compare_products to compare two products. "
                    "You may call multiple tools when necessary. "
                    "Use actual tool results only. "
                    "Never invent product names, prices, quantities, "
                    "specifications or availability. "
                    "Do not claim a tool was executed unless it was. "
                    "If a search returns no products, explain that clearly. "
                    "Provide clear and helpful recommendations."
                )
            },
            {
                "role": "user",
                "content": message
            }
        ]

        # Maximum 5 tool-calling rounds
        for step in range(5):

            response = ollama.chat(
                model=MODEL_NAME,
                messages=messages,
                tools=TOOLS,
                options={
                    "temperature": 0.2
                }
            )

            assistant_message = response["message"]

            # If the model does not request a tool,
            # return its final answer.
            tool_calls = assistant_message.get("tool_calls", [])

            if not tool_calls:
                return assistant_message.get(
                    "content",
                    "Sorry, I could not generate a response."
                )

            # Add assistant tool-call message
            messages.append(assistant_message)

            # Execute requested tools
            for tool_call in tool_calls:

                function_name = tool_call["function"]["name"]

                arguments = tool_call["function"]["arguments"]

                if isinstance(arguments, str):
                    arguments = json.loads(arguments)

                tool_result = execute_tool(
                    function_name,
                    arguments
                )

                # Add tool output to conversation
                messages.append({
                    "role": "tool",
                    "name": function_name,
                    "content": json.dumps(
                        tool_result,
                        default=str,
                        ensure_ascii=False
                    )
                })

        return (
            "I could not complete the request within the "
            "available tool execution steps. Please try again."
        )

    except Exception as error:
        return f"AI service error: {str(error)}"
