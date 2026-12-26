\# Twiggy Genie – System Architecture



\## 1. Overview

Twiggy Genie is an AI-powered food ordering system designed to help users discover restaurants, browse menus, manage carts, and place orders through an intelligent assistant.



\## 2. Architecture Components



\### Commerce API

Built using FastAPI. Provides endpoints for restaurant search, menu retrieval, cart management, order preview, order placement, tracking, and cancellation.



\### Database Layer

Uses SQLAlchemy ORM with SQLite to manage users, restaurants, dishes, carts, cart items, orders, and order confirmations.



\### MCP Server

Provides eight tools through a Streamable HTTP MCP endpoint:

\- search\_restaurants

\- get\_menu

\- add\_to\_cart

\- view\_cart

\- preview\_order

\- place\_order

\- track\_order

\- cancel\_order



\### Authentication

JWT bearer tokens identify users and protect authenticated operations.



\### Guardrails

Validates dietary preferences, allergen exclusions, budget limits, restaurant availability, and explicit order confirmation.



\## 3. Request Flow

1\. User authenticates and receives a token.

2\. User requests restaurants or menus.

3\. MCP tools communicate with the commerce service.

4\. User adds eligible dishes to the cart.

5\. The system previews the order.

6\. The user explicitly confirms before placement.

7\. The user can track or cancel eligible orders.



\## 4. Technology Stack

\- Python

\- FastAPI

\- MCP SDK

\- SQLAlchemy

\- SQLite

\- JWT

\- Uvicorn



\## 5. Security

\- Authenticated user-specific operations.

\- Dietary and allergen checks.

\- Server-side budget validation.

\- Time-limited order confirmation.

\- Protection against unauthorized order access.

