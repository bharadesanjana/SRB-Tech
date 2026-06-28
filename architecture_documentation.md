# SRB Tech Multi-Agent Architecture Documentation

This document describes the architectural layout of the SRB Tech multi-agent platform, designed using the **Google Agent Development Kit (ADK)** and the **Model Context Protocol (MCP)**. This system is optimized for high-performance e-commerce and retail operations, featuring persistent memory, fallback routing, and multi-agent collaboration.

---

## 1. System Overview

The SRB Tech AI backend leverages a hierarchical multi-agent structure where a central Orchestrator coordinates specialized agents to fulfill tasks.

```
                    ┌────────────────────────┐
                    │      Client / UI       │
                    └───────────┬────────────┘
                                │ HTTP POST
                                ▼
                    ┌────────────────────────┐
                    │   OrchestratorAgent    │ (Google ADK LlmAgent)
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌───────────────┐       ┌───────────────┐       ┌───────────────┐
│Inventory Agent│       │Marketing Agent│       │ Product Agent │ (Google ADK Specialists)
└───────┬───────┘       └───────┬───────┘       └───────┬───────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ▼
                    ┌────────────────────────┐
                    │      SRBMCPServer      │ (Model Context Protocol Registry)
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌───────────────┐       ┌───────────────┐       ┌───────────────┐
│Inventory Tools│       │Marketing Tools│       │ Product Tools │ (MCP Toolsets)
└───────┬───────┘       └───────┬───────┘       └───────┬───────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ▼
                    ┌────────────────────────┐
                    │    MongoDB / Services  │ (Data Persistence Layer)
                    └────────────────────────┘
```

---

## 2. Core Components

### 2.1 The Orchestrator (`orchestrator_agent.py`)
- **Role**: Serves as the central router and controller.
- **Implementation**: Structured as a Google ADK `Agent` with `sub_agents` consisting of the specialist agents.
- **Routing Logic**:
  1. **AI Classification**: Uses Gemini (`gemini-2.0-flash`) to analyze user intent and select the appropriate specialist agent.
  2. **Deterministic Fallback**: Automatically reverts to rule-based keyword matching if Gemini is rate-limited (e.g. `429 Resource Exhausted`) or unavailable.

### 2.2 Google ADK Specialist Agents
Each agent is wrapped as a `google.adk.agents.Agent` instance, featuring unique system prompts, target models, and isolation scopes.
- **Inventory Agent** (`inventory_agent.py`): Performs stock analysis, out-of-stock alerts, and generates restock suggestions.
- **Marketing Agent** (`marketing_agent.py`): Generates platform-specific copy (Instagram, WhatsApp) and campaign taglines.
- **Product Agent** (`product_agent.py`): Recommends pricing strategies, generates SEO-optimized descriptions, and suggests metadata tags.
- **Retail Agent** (`retail_agent.py`): Serves as a fallback general business advisor.

### 2.3 Model Context Protocol (MCP) Tools
Tools are registered under a unified, ADK-compatible registry (`mcp_server.py`) and invoked using JSON Schema contracts:
- `get_products`: Returns catalog items with search and category filters.
- `get_low_stock_products`: Identifies stock depletion alerts under a configurable threshold.
- `generate_marketing_content`: Platform-specific creative copy generation.
- `generate_product_description`: Structural SEO listing optimizer.

### 2.4 Persistence Layer
- **MongoDB**: Stores user messages, agent selections, execution metadata, and persistent conversation history.

---

## 3. Collaborative Scenarios

1. **Stock Alert to Promotion**:
   - The Orchestrator invokes `get_low_stock_products` via the MCP server.
   - It delegates the alert to the **Inventory Agent** to format the stock status.
   - The user requests a clearance campaign for the low-stock items. The Orchestrator routes the context to the **Marketing Agent**, which calls the `generate_marketing_content` tool to create targeted WhatsApp notifications.

2. **Listing Optimization**:
   - The Orchestrator receives a raw product listing and routes it to the **Product Agent**.
   - The Product Agent generates an improved title and tags, then passes the output to the **Marketing Agent** to draft social media launch captions.
