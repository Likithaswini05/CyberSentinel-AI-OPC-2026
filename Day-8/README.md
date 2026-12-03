# Day-8: Multi-Agent Workforce with Supervisor (Sweet Crumbs Bakery)

## Overview
Day-8 implements a LangGraph Supervisor multi-agent system for **Sweet Crumbs Bakery** with strict role cards, shared `TeamState` ownership, human-in-the-loop owner approval (`interrupt` / `Command(resume=...)`), `recursion_limit=15`, `GraphRecursionError` protection, and privacy-safe logging (`team.log`).

## Architecture & Role Cards
- **Marketing Agent (`marketing_agent`)**: Drafts promotional Instagram posts using verified menu prices only. Never invents offers, never publishes automatically, and requires owner review.
- **Sales & Support Agent (`sales_agent`)**: Answers customer questions (`get_price`, `is_open`, `search_faq`) and collects complete order details (`item`, `quantity`, `customer_name`, `delivery_or_pickup`, `contact`). Never approves or saves orders.
- **Owner Approval Agent (`owner_approval_agent`)**: Pauses execution via LangGraph `interrupt()` until the authenticated owner approves or declines.
- **Operations Agent (`operations_agent`)**: Processes **only** owner-approved orders, saves to CSV (`Day-8/data/orders.csv`), and generates confirmed invoices.
- **Decline Agent (`decline_agent`)**: Sends a polite decline message when the owner rejects an order without saving or issuing a confirmed invoice.

## Run Locally (Windows PowerShell)
```powershell
.\.venv\Scripts\python.exe Day-8/app.py
```
- Type normally to chat as a Customer.
- Prefix with `/owner ` (e.g., `/owner Draft a weekend Instagram post`) to simulate an authenticated Owner session.
