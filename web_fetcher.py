import requests
import json
from typing import Dict, Any

def fetch_website_data(url: str, method: str = "GET", headers: Dict[str, str] = None, params: Dict[str, Any] = None) -> Dict:
    """
    Fetch data from a website using the specified method, headers, and parameters.
    
    Args:
        url (str): The URL to fetch data from
        method (str): HTTP method (GET, POST, etc.)
        headers (Dict[str, str]): HTTP headers
        params (Dict[str, Any]): URL parameters
    
    Returns:
        Dict: Response data including status code, headers, and content
    """
    try:
        # Set default headers if none provided
        if headers is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        
        # Make the request
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            timeout=30
        )
        
        # Prepare the response data
        result = {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "content": response.text
        }
        
        # Try to parse JSON if the content type is JSON
        if "application/json" in response.headers.get("content-type", ""):
            try:
                result["json"] = response.json()
            except json.JSONDecodeError:
                result["json"] = None
        
        return result
    
    except requests.RequestException as e:
        return {
            "error": str(e),
            "status_code": 500
        }

# Example usage
if __name__ == "__main__":
    # Example 1: Simple GET request
    result = fetch_website_data("https://myflows.zhidaoauto.com/deploy/task/firmware")
    print("Example 1 - GitHub API:")
    print(json.dumps(result, indent=2))
