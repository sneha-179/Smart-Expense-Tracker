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
    "Food & Dining":     ["restaurant", "cafe", "coffee", "pizza", "burger", "zomato", "swiggy", "food", "lunch", "dinner", "breakfast"],
    "Groceries":         ["grocery", "supermarket", "vegetables", "fruits", "big bazaar", "dmart", "milk", "bread"],
    "Transportation":    ["uber", "ola", "metro", "bus", "auto", "cab", "taxi", "rapido"],
    "Fuel":              ["petrol", "diesel", "fuel", "gas station", "cng"],
    "Shopping":          ["amazon", "flipkart", "myntra", "clothes", "shirt", "shoes", "mall"],
    "Entertainment":     ["movie", "netflix", "prime", "hotstar", "spotify", "concert", "game"],
    "Health & Medical":  ["hospital", "doctor", "medicine", "pharmacy", "chemist", "clinic", "test", "apollo"],
    "Gym & Fitness":     ["gym", "fitness", "yoga", "workout", "protein", "supplement"],
    "Education":         ["course", "udemy", "book", "college", "tuition", "fees", "coaching"],
    "Utilities":         ["electricity", "water", "internet", "wifi", "broadband", "bill", "recharge"],
    "Rent":              ["rent", "landlord", "pg", "hostel", "accommodation"],
    "Travel":            ["flight", "hotel", "irctc", "train", "makemytrip", "goibibo", "airbnb", "trip"],
    "Personal Care":     ["salon", "haircut", "spa", "skincare", "cosmetics", "parlour"],
    "Subscriptions":     ["subscription", "membership", "annual plan", "premium"],
    "Electronics":       ["laptop", "phone", "charger", "headphones", "mobile", "gadget"],
    "Gifts & Donations": ["gift", "donation", "charity", "birthday", "anniversary"],
    "Investment":        ["mutual fund", "stocks", "sip", "zerodha", "groww", "crypto"],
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
You are an expense categorizer. Based on the details below, return ONLY the category name from this list.
Do not explain. Do not add punctuation. Just the category name.

Expense Title: {title}
Description: {description if description else 'not provided'}
Amount: ₹{amount}

Categories to pick from:
{chr(10).join(f'- {c}' for c in CATEGORIES)}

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