\# Twiggy Genie



AI-powered food ordering assistant built using Python, FastAPI, and the Model Context Protocol (MCP).



\## Features

\- Restaurant discovery and menu browsing.

\- Natural-language food ordering support through MCP tools.

\- User authentication using JWT.

\- Cart management and order previews.

\- Order placement, tracking, and cancellation.

\- Dietary preference and allergen validation.

\- Budget restrictions and order confirmation.



\## Technology Stack

\- Python

\- FastAPI

\- SQLAlchemy

\- SQLite

\- JWT Authentication

\- MCP

\- Uvicorn



\## Project Structure

\- `backend/` – API, database models, commerce logic, order services, and MCP server.

\- `dataset/` – Restaurant, dish, and evaluation intent datasets.



\## Running the Backend

```bash

cd backend

python -m uvicorn main:app --reload

```



API documentation: `http://127.0.0.1:8000/docs`



\## Status

Backend API and MCP server startup have been tested locally. Public deployment and end-to-end application testing remain to be completed.

