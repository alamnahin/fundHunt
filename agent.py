import os
import requests
import google.generativeai as genai
from tavily import TavilyClient
from datetime import datetime

# --- CONFIGURATION ---
# We use os.getenv so the code is safe to upload to GitHub
TAVILY_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# --- 1. LOAD PORTFOLIO ---
# Ensure you have a file named 'portfolio.txt' in the same folder!
try:
    with open("portfolio.txt", "r") as f:
        PORTFOLIO_CONTEXT = f.read()
except FileNotFoundError:
    print("Error: portfolio.txt not found.")
    exit(1)

# --- 2. SEARCH FUNCTION (Tavily) ---
def search_opportunities():
    print("Searching the web...")
    tavily = TavilyClient(api_key=TAVILY_KEY)
    
    # We add specific academic keywords to improve accuracy
    query = f"funded masters/PhD studentships computer science machine learning {datetime.now().year} application deadline stipend"
    
    # 'search_depth="advanced"' allows it to scrape content from the results
    response = tavily.search(query=query, search_depth="advanced", max_results=5)
    return response['results']

# --- 3. FILTER FUNCTION (Gemini) ---
def filter_opportunities(opportunities):
    print("Filtering results with Gemini...")
    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    # Prepare the search data for the LLM
    search_summary = "\n".join([f"- {item['title']}: {item['content']} (Link: {item['url']})" for item in opportunities])
    
    prompt = f"""
    You are a career assistant for a Computer Science graduate.
    
    USER PORTFOLIO SUMMARY:
    {PORTFOLIO_CONTEXT}
    
    TODAY'S SEARCH RESULTS:
    {search_summary}
    
    INSTRUCTIONS:
    1. Analyze the search results.
    2. Select ONLY the opportunities that are relevant to the user's portfolio.
    3. If a result is just a generic university homepage with no specific PhD listing, ignore it.
    4. Format the output as a clean Markdown list.
    5. For each match, write a 1-sentence "Why it fits" explanation.
    6. If NO relevant matches are found, strictly output: "No relevant matches found."
    """
    
    response = model.generate_content(prompt)
    return response.text

# --- 4. NOTIFICATION FUNCTION (Telegram) ---
def send_telegram(message):
    print("Sending Telegram notification...")
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID, 
        "text": message, 
        "parse_mode": "Markdown"
    }
    resp = requests.post(url, json=payload)
    if resp.status_code != 200:
        print(f"Failed to send Telegram: {resp.text}")

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    try:
        raw_results = search_opportunities()
        if not raw_results:
            print("Tavily found no results.")
        else:
            analysis = filter_opportunities(raw_results)
            
            # Only message you if there is something worth reading
            if "No relevant matches found" not in analysis:
                header = f"🎓 **Daily Scholarship Report** ({datetime.now().strftime('%Y-%m-%d')})\n\n"
                send_telegram(header + analysis)
                print("Success! Notification sent.")
            else:
                print("Analysis complete. No good matches today.")
                
    except Exception as e:
        print(f"An error occurred: {e}")