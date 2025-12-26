"""
Explanation module: generate elaborate, engaging, user-friendly explanations.
Makes the user want to ask more questions!
"""
from app.render import cents_to_dollars
import random


def safe_get(row, key, default=None):
    """Safely get value from row (works with both dict and sqlite3.Row)."""
    try:
        if hasattr(row, 'get'):
            return row.get(key, default)
        else:
            # sqlite3.Row object
            return row[key] if key in row.keys() else default
    except (KeyError, IndexError, TypeError):
        return default


def get_follow_up_suggestions(context, role):
    """Get relevant follow-up question suggestions based on context."""
    if "customer" in context.lower():
        if role == "admin":
            return [
                "💡 Try asking: 'Which customer has the longest name?'",
                "💡 Try asking: 'List customers from New York'",
                "💡 Try asking: 'Show me customer emails'"
            ]
        else:
            return [
                "💡 Try asking: 'Show my info'",
                "💡 Try asking: 'What products are available?'"
            ]
    elif "product" in context.lower():
        return [
            "💡 Try asking: 'Which products are under $50?'",
            "💡 Try asking: 'Show me Electronics products'",
            "💡 Try asking: 'What's the most expensive item?'",
            "💡 Try asking: 'Which products are out of stock?'"
        ]
    elif "price" in context.lower():
        return [
            "💡 Try asking: 'Show cheapest products'",
            "💡 Try asking: 'What's the average product price?'",
            "💡 Try asking: 'List products by price'"
        ]
    else:
        return [
            "💡 Try asking: 'How many products are there?'",
            "💡 Try asking: 'Show products in stock'",
            "💡 Try asking: 'List all categories'"
        ]


def explain_results(rows, column_names, intent_name, sql, role="admin"):
    """
    Generate an elaborate, engaging explanation of the query results.
    Encourages users to explore more!
    """
    if not rows:
        empty_responses = [
            "🔍 No records found matching your query. Try broadening your search!",
            "📭 The database returned no results. Perhaps try different criteria?",
            "🤔 No matches found. Want to try a different question?"
        ]
        return random.choice(empty_responses)
    
    num_rows = len(rows)
    explanation_parts = []
    follow_ups = []
    
    # Analyze the SQL to understand what was queried
    sql_lower = sql.lower()
    
    # =========================================
    # CUSTOMER-RELATED QUERIES
    # =========================================
    if "customers" in sql_lower:
        if "count" in sql_lower:
            count = safe_get(rows[0], "total_count", num_rows)
            explanation_parts.append(f"📊 **Customer Statistics**: Your database contains **{count} registered customers**!")
            explanation_parts.append(f"That's a great customer base to work with.")
            if role == "admin":
                follow_ups.append("💡 Want to see who they are? Ask: 'List all customers'")
                follow_ups.append("💡 Curious about locations? Ask: 'Show customer addresses'")
        else:
            explanation_parts.append(f"👥 **Customer Data Retrieved**: Found **{num_rows} customer record(s)**.")
            
            # Analyze the data
            if num_rows > 1:
                explanation_parts.append(f"Here's a snapshot of your customer base:")
                # Count unique cities if address is available
                addresses = [safe_get(r, "address", "") for r in rows if safe_get(r, "address")]
                if addresses:
                    cities = set()
                    for addr in addresses:
                        parts = addr.split(",")
                        if len(parts) >= 2:
                            cities.add(parts[-1].strip())
                    if cities:
                        explanation_parts.append(f"  • Customers are located in {len(cities)} different cities")
            
            if role == "admin":
                follow_ups.append("💡 Want contact info? Ask: 'Show customer emails and phones'")
    
    # =========================================
    # PRODUCT-RELATED QUERIES
    # =========================================
    elif "products" in sql_lower:
        if "count" in sql_lower:
            count = safe_get(rows[0], "total_count", num_rows)
            explanation_parts.append(f"📦 **Product Inventory**: Your catalog has **{count} products**!")
            follow_ups.append("💡 Explore more: 'Show products by category'")
            follow_ups.append("💡 Check availability: 'Which products are out of stock?'")
        else:
            explanation_parts.append(f"🛍️ **Product Catalog**: Retrieved **{num_rows} product(s)**.")
            
            # Analyze prices
            prices = [safe_get(r, "price_cents", 0) for r in rows if safe_get(r, "price_cents")]
            if prices:
                min_price = min(prices)
                max_price = max(prices)
                avg_price = sum(prices) / len(prices)
                
                explanation_parts.append(f"\n📈 **Price Analysis**:")
                explanation_parts.append(f"  • Cheapest: {cents_to_dollars(min_price)}")
                explanation_parts.append(f"  • Most expensive: {cents_to_dollars(max_price)}")
                explanation_parts.append(f"  • Average price: {cents_to_dollars(int(avg_price))}")
            
            # Analyze stock
            stocks = [safe_get(r, "stock_qty", 0) for r in rows if safe_get(r, "stock_qty") is not None]
            if stocks:
                in_stock = sum(1 for s in stocks if s > 0)
                out_of_stock = sum(1 for s in stocks if s == 0)
                low_stock = sum(1 for s in stocks if 0 < s <= 5)
                
                explanation_parts.append(f"\n📊 **Stock Status**:")
                explanation_parts.append(f"  • In stock: {in_stock} products")
                if out_of_stock > 0:
                    explanation_parts.append(f"  • ⚠️ Out of stock: {out_of_stock} products")
                if low_stock > 0:
                    explanation_parts.append(f"  • ⚡ Low stock (≤5): {low_stock} products - consider restocking!")
            
            # Analyze categories
            categories = [safe_get(r, "category", "") for r in rows if safe_get(r, "category")]
            if categories:
                unique_cats = set(categories)
                cat_counts = {cat: categories.count(cat) for cat in unique_cats}
                top_cat = max(cat_counts, key=cat_counts.get)
                
                explanation_parts.append(f"\n🏷️ **Categories**: Spanning {len(unique_cats)} categories")
                explanation_parts.append(f"  • Most products in: {top_cat} ({cat_counts[top_cat]} items)")
            
            follow_ups.append("💡 Filter by price: 'Show products under $30'")
            follow_ups.append("💡 Explore category: 'List Electronics products'")
    
    # =========================================
    # CATEGORY QUERIES
    # =========================================
    elif "category" in sql_lower or "distinct category" in sql_lower:
        explanation_parts.append(f"🏷️ **Categories Available**: Found **{num_rows} product categories**.")
        if rows:
            cats = [safe_get(r, "category", "") for r in rows if safe_get(r, "category")]
            if cats:
                explanation_parts.append(f"Categories: {', '.join(cats[:6])}")
        follow_ups.append("💡 Explore a category: 'Show Electronics products'")
    
    # =========================================
    # GENERIC/OTHER QUERIES
    # =========================================
    else:
        explanation_parts.append(f"✅ **Query Complete**: Retrieved **{num_rows} record(s)**.")
        
        # Try to provide insights based on column names
        for col in column_names:
            col_lower = col.lower()
            
            # Handle price columns
            if "price" in col_lower or "cents" in col_lower:
                values = [safe_get(r, col, 0) for r in rows if safe_get(r, col) is not None]
                if values:
                    if len(values) == 1:
                        explanation_parts.append(f"  • {col}: {cents_to_dollars(values[0])}")
                    else:
                        total = sum(values)
                        explanation_parts.append(f"  • Total {col}: {cents_to_dollars(total)}")
            
            # Handle count columns
            elif "count" in col_lower or "total" in col_lower:
                value = safe_get(rows[0], col, 0)
                if value is not None:
                    explanation_parts.append(f"  • {col}: {value}")
            
            # Handle stock columns
            elif "stock" in col_lower:
                values = [safe_get(r, col, 0) for r in rows if safe_get(r, col) is not None]
                if values:
                    total = sum(values)
                    explanation_parts.append(f"  • Total stock: {total} units")
    
    # =========================================
    # GENERATE PLAIN ENGLISH PARAGRAPH SUMMARY
    # =========================================
    paragraph_summary = generate_paragraph_summary(rows, column_names, sql_lower, num_rows, role)
    
    # =========================================
    # BUILD FINAL RESPONSE
    # =========================================
    response = "\n".join(explanation_parts)
    
    # Add paragraph summary
    if paragraph_summary:
        response += f"\n\n{paragraph_summary}"
    
    # Add a random follow-up suggestion
    if follow_ups:
        response += "\n\n" + random.choice(follow_ups)
    else:
        # Generic follow-ups
        generic_suggestions = get_follow_up_suggestions(sql, role)
        if generic_suggestions:
            response += "\n\n" + random.choice(generic_suggestions)
    
    return response


def generate_paragraph_summary(rows, column_names, sql_lower, num_rows, role="admin"):
    """Generate a plain English paragraph explaining the query results."""
    if not rows:
        return None
    
    summary_parts = []
    
    # Customer-related queries
    if "customers" in sql_lower:
        if "count" in sql_lower:
            count = safe_get(rows[0], "total_count", num_rows)
            summary_parts.append(f"Your database contains {count} registered customers in total.")
            summary_parts.append("This represents the complete customer base in your system.")
        else:
            summary_parts.append(f"This query returned {num_rows} customer record{'s' if num_rows != 1 else ''}.")
            if num_rows > 1:
                summary_parts.append("These customers represent a diverse group from various locations and backgrounds.")
            else:
                customer = rows[0]
                name = safe_get(customer, "name", "")
                if name:
                    summary_parts.append(f"This is the information for {name}.")
    
    # Product-related queries
    elif "products" in sql_lower:
        if "count" in sql_lower:
            count = safe_get(rows[0], "total_count", num_rows)
            summary_parts.append(f"Your product catalog contains {count} items across different categories.")
            summary_parts.append("This is the total number of products available in your inventory.")
        else:
            summary_parts.append(f"This search found {num_rows} product{'s' if num_rows != 1 else ''} matching your criteria.")
            
            # Add price context if applicable
            prices = [safe_get(r, "price_cents", 0) for r in rows if safe_get(r, "price_cents")]
            if prices:
                min_price = min(prices)
                max_price = max(prices)
                avg_price = sum(prices) / len(prices)
                if min_price == max_price:
                    summary_parts.append(f"All items are priced at {cents_to_dollars(min_price)}.")
                else:
                    summary_parts.append(f"The prices range from {cents_to_dollars(min_price)} to {cents_to_dollars(max_price)}, with an average price of {cents_to_dollars(int(avg_price))}.")
            
            # Add stock context
            stocks = [safe_get(r, "stock_qty", 0) for r in rows if safe_get(r, "stock_qty") is not None]
            if stocks:
                total_stock = sum(stocks)
                in_stock_count = sum(1 for s in stocks if s > 0)
                out_of_stock_count = sum(1 for s in stocks if s == 0)
                if in_stock_count == num_rows:
                    summary_parts.append(f"All {num_rows} product{'s are' if num_rows != 1 else ' is'} currently in stock, with a total inventory of {total_stock} units.")
                elif in_stock_count > 0:
                    summary_parts.append(f"Out of these, {in_stock_count} {'are' if in_stock_count != 1 else 'is'} currently available in stock.")
                    if out_of_stock_count > 0:
                        summary_parts.append(f"{out_of_stock_count} {'items are' if out_of_stock_count != 1 else 'item is'} currently out of stock.")
            
            # Add category context
            categories = [safe_get(r, "category", "") for r in rows if safe_get(r, "category")]
            if categories:
                unique_cats = set(categories)
                if len(unique_cats) == 1:
                    summary_parts.append(f"All products belong to the {categories[0]} category.")
                elif len(unique_cats) <= 3:
                    summary_parts.append(f"These products span {len(unique_cats)} categories: {', '.join(unique_cats)}.")
                else:
                    summary_parts.append(f"These products are distributed across {len(unique_cats)} different categories.")
    
    # Category queries
    elif "category" in sql_lower or "distinct category" in sql_lower:
        summary_parts.append(f"Your store offers products in {num_rows} different categor{'ies' if num_rows != 1 else 'y'}.")
        if rows:
            cats = [safe_get(r, "category", "") for r in rows if safe_get(r, "category")]
            if cats and len(cats) <= 6:
                summary_parts.append(f"These include: {', '.join(cats)}.")
            elif cats:
                summary_parts.append("This provides a comprehensive range of product types for your customers.")
    
    # Generic queries
    else:
        summary_parts.append(f"This query returned {num_rows} record{'s' if num_rows != 1 else ''}.")
        
        # Try to infer what was queried from column names
        if "price" in str(column_names).lower() or "cents" in str(column_names).lower():
            prices = []
            for row in rows:
                for col in column_names:
                    if "price" in col.lower() or "cents" in col.lower():
                        val = safe_get(row, col, 0)
                        if val and isinstance(val, (int, float)):
                            prices.append(val)
            if prices:
                total = sum(prices)
                summary_parts.append(f"The total value across all price fields is {cents_to_dollars(total)}.")
    
    # Combine into a paragraph
    if summary_parts:
        paragraph = " ".join(summary_parts)
        # Ensure it ends with proper punctuation
        if not paragraph.endswith(('.', '!', '?')):
            paragraph += "."
        return paragraph
    
    return None
