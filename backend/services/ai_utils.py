import random

def analyze_sentiment(text: str):
    """
    Mock sentiment analysis. 
    Returns a sentiment score (0 to 1) and urgency boolean.
    """
    # Simple keyword based urgency
    urgent_keywords = ["urgent", "emergency", "broken", "critical", "help", "failed"]
    is_urgent = any(kw in text.lower() for kw in urgent_keywords)
    
    # Mock sentiment score
    # In a real app, this would use a transformer model
    sentiment_score = random.uniform(0.3, 0.9)
    
    return {
        "sentiment_score": sentiment_score,
        "is_urgent": is_urgent
    }
