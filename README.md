# Reviews Moderation Prototype

This project is a simple prototype for detecting **spam** and **malicious product reviews** in an online store.  
It was built as a front-end demonstration using **HTML**, **CSS**, and **JavaScript**, showing how an admin could identify and manage suspicious reviews before they appear in a shop.

## Features

- Displays a list of examples of product reviews.  
- Detects **spam** and **malicious content** using editable text heuristics:
  - Forbidden or sensitive keywords (editable by the admin).  
  - Excessive use of links.  
  - Repeated words or “call-to-action” phrases like *buy now* or *click here*.  
  - Very short comments with links.  
- Flags each review with colored labels:
  - Red -> **Spam**  
  - Orange -> **Malicious**  
  - Green -> **Safe**
- Simple admin actions: *View details* or *Remove review*.  

## Docker Setup
   ```bash
   docker-compose up --build
   ```
## Environment Variables
- GET_REVIEWS_DISABLED: Set to "true" to disable fetching reviews from Jumpseller API.
- JUMPSERVER_API_KEY: API key for Jumpseller integration.
- JUMPSERVER_API_TOKEN: API token for Jumpseller integration.

