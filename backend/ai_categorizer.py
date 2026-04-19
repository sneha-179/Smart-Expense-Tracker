import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# these are the 15+ categories our tracker supports
CATEGORIES = [
    "Food & Dining",
    "Groceries",
    "Transportation",
    "Fuel",
    "Shopping",
    "Entertainment",
    "Health & Medical",
    "Gym & Fitness",
    "Education",
    "Utilities",
    "Rent",
    "Travel",
    "Personal Care",
    "Subscriptions",
    "Electronics",
    "Gifts & Donations",
    "Investment",
    "Miscellaneous",
]

#keywords for fallback matching if AI fails or returns something invalid
KEYWORD_MAP = {
    "Food & Dining":     ["restaurant", "cafe", "coffee", "pizza", "burger", "zomato", "swiggy", "food", "lunch", "dinner", "breakfast", "biryani", "dominos", "kfc", "subway", "haldirams", "chai", "ice cream", "meal"],
    "Groceries":         ["grocery", "supermarket", "vegetables", "fruits", "big bazaar", "dmart", "milk", "bread", "blinkit", "zepto", "instamart", "more supermarket", "nature basket"],
    "Transportation":    ["uber", "ola", "metro", "bus", "auto", "cab", "taxi", "rapido", "rickshaw", "bus pass", "outstation"],
    "Fuel":              ["petrol", "diesel", "fuel", "gas station", "cng", "refill", "tank fill"],
    "Shopping":          ["amazon", "flipkart", "myntra", "clothes", "shirt", "shoes", "mall", "ajio", "decathlon", "h&m", "jeans", "kurta"],
    "Entertainment":     ["movie", "netflix", "prime", "hotstar", "spotify", "concert", "game", "youtube premium", "bookmyshow", "disney", "gaming", "subscription"],
    "Health & Medical":  ["hospital", "doctor", "medicine", "pharmacy", "chemist", "clinic", "test", "apollo", "dental", "eye checkup", "consultation"],
    "Gym & Fitness":     ["gym", "fitness", "yoga", "workout", "protein", "supplement", "whey", "equipment"],
    "Education":         ["course", "udemy", "book", "college", "tuition", "fees", "coaching", "coursera", "bootcamp", "gate", "learning"],
    "Utilities":         ["electricity", "water", "internet", "wifi", "broadband", "bill", "recharge", "gas cylinder", "advance"],
    "Rent":              ["rent", "landlord", "pg", "hostel", "accommodation", "society", "maintenance"],
    "Travel":            ["flight", "hotel", "irctc", "train", "makemytrip", "goibibo", "airbnb", "trip", "resort", "indigo", "treebo", "goa", "booking"],
    "Personal Care":     ["salon", "haircut", "spa", "skincare", "cosmetics", "parlour"],
    "Subscriptions":     ["subscription", "membership", "annual plan", "premium"],
    "Electronics":       ["laptop", "phone", "charger", "headphones", "mobile", "gadget", "smartwatch", "earbuds", "noise", "boat", "realme", "usb", "hub", "sony", "watch"],
    "Gifts & Donations": ["gift", "donation", "charity", "birthday", "anniversary", "wedding", "festival", "ngo"],
    "Investment":        ["mutual fund", "stocks", "sip", "zerodha", "groww", "crypto", "fixed deposit", "ppf", "deposit"],
}


def _keyword_fallback(title: str, description: str = "") -> str:
    # combine both fields and lowercase for matching
    text = f"{title} {description}".lower()

    for category, keywords in KEYWORD_MAP.items():
        if any(kw in text for kw in keywords):
            return category

    # if nothing matched just mark it as misc
    return "Miscellaneous"


def categorize_expense(title: str, description: str = "", amount: float = 0.0) -> str:
    """
    tries Gemini first → falls back to keyword matching
    returns one of the 15+ category names as a string
    """

    api_key = os.getenv("GEMINI_API_KEY", "")

    # skip Gemini if key is placeholder or empty
    if not api_key or api_key == "sk-ant-placeholder-key":
        print("[AI] no valid key found, using keyword matching instead")
        return _keyword_fallback(title, description)

    try:
        model = genai.GenerativeModel("gemini-pro")

        # keeping the prompt short and direct — gemini responds better this way
        prompt = f"""
You are an expense categorizer for an Indian personal finance app.
Based on the expense title below, return ONLY the most appropriate category name from the list.
Do not explain. Do not add punctuation. Just return the exact category name.

Expense Title: {title}
Amount: ₹{amount}

Categories:
{chr(10).join(f'- {c}' for c in CATEGORIES)}

Rules:
- If it's a food delivery app (Zomato, Swiggy) → Food & Dining
- If it's a streaming app (Netflix, Spotify, Hotstar) → Entertainment  
- If it's fuel/petrol/diesel → Fuel not Transportation
- If it's a flight/hotel/train → Travel
- If it's rent/PG/hostel → Rent not Utilities

Your answer:"""

        response = model.generate_content(prompt)
        result = response.text.strip()

        # make sure gemini returned something valid
        # sometimes it gets creative and returns something not in our list
        if result in CATEGORIES:
            return result
        else:
            print(f"[AI] gemini returned '{result}' which isn't in our list, falling back")
            return _keyword_fallback(title, description)

    except Exception as e:
        # don't crash the whole request just because AI failed
        print(f"[AI] gemini failed: {e}, using keyword fallback")
        return _keyword_fallback(title, description)