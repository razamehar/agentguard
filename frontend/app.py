import plotly.express as px
from auth import exchange_code, get_login_url, validate_state, get_logout_url

import httpx
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="AgentGuard",
    page_icon="A",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ================================================================
# DESIGN SYSTEM
# ================================================================

st.markdown(
    """
    <style>
    :root {
        --navy: #142D4E;
        --blue: #175CD3;
        --blue-light: #EFF6FF;
        --text: #25364A;
        --muted: #64748B;
        --border: #E5EAF0;
        --background: #F5F7FA;
        --white: #FFFFFF;
        --green: #067647;
        --red: #B42318;
        --amber: #B54708;
    }

    .stApp {
        background: var(--background);
        color: var(--text);
        font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .block-container {
        max-width: 1550px;
        padding: 2rem 2.5rem 3rem;
    }

    [data-testid="stSidebar"] {
        background: var(--white);
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    [data-testid="stSidebar"] h1 {
        color: var(--navy) !important;
        font-size: 1.65rem !important;
        font-weight: 800 !important;
        letter-spacing: -0.8px;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {
        color: var(--muted);
    }

    h1, h2, h3 {
        color: var(--navy) !important;
        font-weight: 680 !important;
        letter-spacing: -0.5px;
    }

    h1 {
        font-size: 1.9rem !important;
    }

    h2 {
        font-size: 1.35rem !important;
    }

    h3 {
        font-size: 1.05rem !important;
    }

    [data-testid="stCaptionContainer"] {
        color: var(--muted);
    }

    [data-testid="stMetric"] {
        background: var(--white);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.15rem 1.3rem;
        box-shadow: 0 2px 5px rgba(16, 24, 40, 0.025);
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted) !important;
        font-size: 0.84rem;
        font-weight: 550;
    }

    [data-testid="stMetricValue"] {
        color: var(--navy) !important;
        font-size: 1.75rem;
        font-weight: 750;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        min-height: 40px;
        border-radius: 7px;
        border: 1px solid var(--border);
        background: white;
        color: var(--navy);
        font-weight: 600;
    }

    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        background: var(--blue);
        color: white;
        border-color: var(--blue);
    }

    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        background: #1849A9;
        border-color: #1849A9;
        color: white;
    }

    input, textarea {
        background: white !important;
        color: var(--text) !important;
        border-radius: 7px !important;
    }

    [data-baseweb="select"] > div {
        background: white;
        border-color: var(--border);
    }

    [data-testid="stDataFrame"] {
        background: white;
        border: 1px solid var(--border);
        border-radius: 10px;
        overflow: hidden;
    }

    [data-testid="stForm"],
    [data-testid="stExpander"] {
        background: white;
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 0.65rem;
    }

    [data-baseweb="tab-list"] {
        gap: 1rem;
    }

    [data-testid="stAlert"] {
        border-radius: 8px;
    }

    hr {
        border-color: var(--border);
    }

    .page-description {
        color: #64748B;
        font-size: 0.95rem;
        margin-top: -0.6rem;
        margin-bottom: 1.4rem;
    }

    .section-label {
        color: #64748B;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.45rem;
    }

    .sidebar-brand {
        color: #142D4E;
        font-size: 1.5rem;
        font-weight: 800;
        letter-spacing: -0.7px;
    }

    .sidebar-subtitle {
        color: #64748B;
        font-size: 0.69rem;
        font-weight: 650;
        letter-spacing: 0.1em;
    }

    .session-card {
        background: #F0FDF4;
        border: 1px solid #BBF7D0;
        border-radius: 9px;
        padding: 12px;
        margin-top: 12px;
    }

    .session-label {
        color: #64748B;
        font-size: 0.7rem;
        font-weight: 650;
        letter-spacing: 0.07em;
    }

    .session-value {
        color: #067647;
        font-size: 0.9rem;
        font-weight: 700;
        margin-top: 3px;
    }

    .info-panel {
        background: white;
        border: 1px solid var(--border);
        border-radius: 11px;
        padding: 1rem 1.2rem;
    }

    .muted-text {
        color: #64748B;
        font-size: 0.86rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ================================================================
# LOGOUT SESSION CLEANUP
# ================================================================

if st.query_params.get("logout") == "1":
    for key in [
        "access_token",
        "id_token",
        "user_info",
        "payment",
        "registration",
    ]:
        st.session_state.pop(key, None)

    st.query_params.clear()
    st.rerun()


# ================================================================
# KEYCLOAK AUTHENTICATION
# ================================================================

if "access_token" not in st.session_state:
    query_params = st.query_params

    if "code" in query_params:
        code = query_params["code"]
        state = query_params.get("state")

        if not validate_state(state):
            st.error("Invalid or expired login state. Please try again.")
            st.stop()

        try:
            token = exchange_code(code, state)

            st.session_state.access_token = token["access_token"]
            st.session_state.user_info = token
            st.session_state.id_token = token.get("id_token")

            st.query_params.clear()
            st.rerun()

        except Exception as exc:
            st.error(f"Keycloak login failed: {exc}")
            st.stop()

    login_url, _ = get_login_url()

    st.title("AgentGuard")
    st.subheader("Trust and authorisation for AI-powered payments")
    st.write(
        "A security and authorisation layer for autonomous AI transactions."
    )

    st.link_button("Login with Keycloak", login_url, type="primary")
    st.stop()


# ================================================================
# SESSION STATE
# ================================================================

for key, default in {
    "payment": None,
    "registration": None,
    "last_api_error": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ================================================================
# API HELPER
# ================================================================

API_URL = st.sidebar.text_input(
    "Backend URL",
    "http://127.0.0.1:8000",
).rstrip("/")


def api(method, path, show_error=True, **kwargs):
    st.session_state.last_api_error = None

    try:
        response = httpx.request(
            method,
            f"{API_URL}{path}",
            headers={
                "Authorization": f"Bearer {st.session_state.access_token}"
            },
            timeout=60,
            **kwargs,
        )

        response.raise_for_status()
        return response.json() if response.content else {}

    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get(
                "detail",
                exc.response.text,
            )
        except ValueError:
            detail = exc.response.text

        st.session_state.last_api_error = {
            "status": exc.response.status_code,
            "detail": detail,
        }

        if show_error:
            if exc.response.status_code >= 500:
                st.error(
                    "The payment service could not process this request. "
                    "Please try again."
                )
            else:
                st.warning(str(detail))

    except httpx.RequestError:
        st.session_state.last_api_error = {
            "status": None,
            "detail": "Backend unavailable",
        }

        if show_error:
            st.error(
                "Cannot connect to AgentGuard. Check the backend service."
            )

    except ValueError:
        if show_error:
            st.error("AgentGuard returned an invalid response.")

    return None


def money(value):
    try:
        return f"{float(value):,.2f}"
    except (ValueError, TypeError):
        return "0.00"


def page_header(title, description):
    st.title(title)
    st.markdown(
        f'<div class="page-description">{description}</div>',
        unsafe_allow_html=True,
    )


def transaction_dataframe(transactions):
    rows = []

    for item in transactions:
        timestamp = item.get("timestamp") or ""

        rows.append({
            "Date": str(timestamp)[:19].replace("T", " "),
            "Type": (
                item.get("transaction_type", "")
                .replace("_", " ")
                .title()
            ),
            "Recipient / Merchant": (
                item.get("recipient_name")
                or item.get("merchant_name")
                or "-"
            ),
            "Amount (EUR)": money(item.get("amount", 0)),
            "Status": (
                item.get("status", "")
                .replace("_", " ")
                .title()
            ),
            "Transaction ID": item.get("transaction_id", "-"),
        })

    return pd.DataFrame(rows)


# ================================================================
# PAYMENT INSTRUCTION
# ================================================================

def submit_instruction(instruction):
    result = api(
        "POST",
        "/payments/propose",
        show_error=False,
        params={"instruction": instruction},
    )

    if result:
        st.session_state.payment = result
        st.session_state.registration = None
        st.rerun()
        return

    error = st.session_state.last_api_error or {}
    detail = str(error.get("detail", ""))
    status_code = error.get("status")

    if "is not an approved recipient" in detail:
        name = detail.split(" is not an approved recipient")[0]

        st.session_state.registration = {
            "type": "recipient",
            "name": name,
            "instruction": instruction,
        }
        st.rerun()

    elif "is not registered" in detail:
        name = detail.split(" is not registered")[0]

        st.session_state.registration = {
            "type": "merchant",
            "name": name,
            "instruction": instruction,
        }
        st.rerun()

    elif status_code == 400 or status_code == 422:
        st.warning(detail)

    else:
        st.error(
            "We couldn't process this instruction. "
            "Please check the details and try again."
        )


# ================================================================
# PAYMENT DISPLAY
# ================================================================

def show_payment(payment):
    proposal = payment.get("proposal", {})

    if not proposal:
        return

    col1, col2, col3 = st.columns(3)

    col1.metric("Amount", money(proposal.get("amount", 0)))

    col2.metric(
        "Transaction",
        proposal.get("transaction_type", "-")
        .replace("_", " ")
        .title(),
    )

    col3.metric(
        "Status",
        payment.get("status", "-")
        .replace("_", " ")
        .title(),
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        if proposal.get("recipient_name"):
            st.markdown("**Recipient**")
            st.write(proposal["recipient_name"])
            st.caption(
                f'IBAN: {proposal.get("recipient_iban", "-")}'
            )

        if proposal.get("merchant_name"):
            st.markdown("**Merchant**")
            st.write(proposal["merchant_name"])

    with right:
        st.markdown("**Description**")
        st.write(proposal.get("description", "-"))

        st.markdown("**Payment reference**")
        st.code(payment.get("payment_id", "-"))


# ================================================================
# TRANSACTION RECEIPT
# ================================================================

def show_receipt(transaction):
    st.success("Payment completed successfully.")

    st.subheader("Transaction receipt")

    rows = [
        ("Transaction ID", transaction.get("transaction_id")),
        ("Payment ID", transaction.get("payment_id")),
        (
            "Transaction type",
            transaction.get("transaction_type", "")
            .replace("_", " ")
            .title(),
        ),
        ("Amount (EUR)", money(transaction.get("amount", 0))),
    ]

    if transaction.get("recipient_name"):
        rows.extend([
            ("Recipient", transaction["recipient_name"]),
            ("IBAN", transaction.get("recipient_iban")),
        ])

    if transaction.get("merchant_name"):
        rows.append(("Merchant", transaction.get("merchant_name")))

    rows.extend([
        ("Description", transaction.get("description")),
        ("Date", transaction.get("timestamp")),
        (
            "Execution mode",
            transaction.get("execution_mode", "simulated").title(),
        ),
        (
            "Status",
            transaction.get("status", "completed").title(),
        ),
    ])

    st.table([
        {"Field": key, "Value": str(value or "-")}
        for key, value in rows
    ])


# ================================================================
# RECIPIENT / MERCHANT REGISTRATION
# ================================================================

def show_registration():
    registration = st.session_state.registration

    if not registration:
        return

    kind = registration["type"]
    name = registration["name"]

    st.divider()
    st.subheader("Registration required")

    if kind == "recipient":
        st.warning(
            f"{name} is not in your approved recipient list. "
            "Register the recipient to continue."
        )

        with st.form("inline_recipient_registration"):
            recipient_name = st.text_input(
                "Recipient name",
                value=name,
            )
            iban = st.text_input("IBAN")

            submitted = st.form_submit_button(
                "Register recipient and continue",
                type="primary",
            )

        if submitted:
            if not recipient_name.strip() or not iban.strip():
                st.warning(
                    "Enter both the recipient name and IBAN."
                )

            else:
                result = api(
                    "POST",
                    "/recipients",
                    show_error=False,
                    json={
                        "name": recipient_name.strip(),
                        "iban": iban.strip(),
                    },
                )

                error = st.session_state.last_api_error or {}

                duplicate = (
                    error.get("status") == 409
                    and "already"
                    in str(error.get("detail", "")).lower()
                )

                if result or duplicate:
                    submit_instruction(registration["instruction"])

                elif error:
                    st.warning(str(error.get("detail")))

    else:
        st.warning(
            f"{name} is not registered as a merchant. "
            "Register it to continue."
        )

        with st.form("inline_merchant_registration"):
            merchant_name = st.text_input(
                "Merchant name",
                value=name,
            )
            description = st.text_input("Description")

            submitted = st.form_submit_button(
                "Register merchant and continue",
                type="primary",
            )

        if submitted:
            if not merchant_name.strip():
                st.warning("Enter a merchant name.")

            else:
                result = api(
                    "POST",
                    "/merchants",
                    show_error=False,
                    json={
                        "name": merchant_name.strip(),
                        "description": description.strip() or None,
                    },
                )

                error = st.session_state.last_api_error or {}

                duplicate = (
                    error.get("status") == 409
                    and "already"
                    in str(error.get("detail", "")).lower()
                )

                if result or duplicate:
                    submit_instruction(registration["instruction"])

                elif error:
                    st.warning(str(error.get("detail")))

    if st.button("Cancel registration"):
        st.session_state.registration = None
        st.rerun()


# ================================================================
# SIDEBAR AND NAVIGATION
# ================================================================

st.sidebar.markdown(
    '<div class="sidebar-brand">AgentGuard</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown(
    '<div class="sidebar-subtitle">TRUST LAYER FOR AI PAYMENTS</div>',
    unsafe_allow_html=True,
)

st.sidebar.divider()

st.sidebar.markdown("**WORKSPACE**")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Payments",
        "Management",
        "Activity",
    ],
    label_visibility="collapsed",
)

st.sidebar.markdown(
    """
    <div class="session-card">
        <div class="session-label">SESSION STATUS</div>
        <div class="session-value">Authenticated</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar.expander("Connection settings"):
    st.caption("Backend API endpoint")
    st.code(API_URL, language=None)

if st.sidebar.button("Log out", use_container_width=True):
    logout_url = get_logout_url(
        st.session_state.get("id_token")
    )

    st.markdown(
        f'<meta http-equiv="refresh" content="0;url={logout_url}">',
        unsafe_allow_html=True,
    )
    st.stop()

st.sidebar.divider()
st.sidebar.caption("AgentGuard | Secure AI transactions")


# ================================================================
# DASHBOARD
# ================================================================

if page == "Dashboard":

    page_header(
        "Dashboard",
        "Monitor payment activity, spending limits and transaction security.",
    )

    summary = api("GET", "/ledger/summary")
    history = api("GET", "/ledger")

    transactions = (
        history.get("transactions", [])
        if isinstance(history, dict)
        else []
    )

    if summary is None:
        st.warning(
            "Dashboard summary is currently unavailable. "
            "Check the backend connection."
        )
    else:
        spending = summary.get("spending_by_currency", {})
        remaining = summary.get("remaining_by_currency", {})
        limit = float(summary.get("daily_spending_limit", 1000))

        eur_spent = float(spending.get("EUR", 0))
        eur_remaining = float(remaining.get("EUR", limit))

        # KPI CARDS
        st.markdown(
            '<div class="section-label">FINANCIAL OVERVIEW</div>',
            unsafe_allow_html=True,
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Daily spending limit",
            f"€{money(limit)}",
        )

        col2.metric(
            "Spent today",
            f"€{money(eur_spent)}",
        )

        col3.metric(
            "Remaining allowance",
            f"€{money(eur_remaining)}",
        )

        col4.metric(
            "Transactions recorded",
            f"{len(transactions):,}",
        )

        st.write("")

        # UTILISATION
        left, right = st.columns([1.5, 1])

        with left:
            with st.container(border=True):
                st.subheader("Daily spending utilisation")

                if limit > 0:
                    utilisation = max(
                        0,
                        min(eur_spent / limit, 1),
                    )

                    st.progress(utilisation)

                    st.markdown(
                        f"**{utilisation * 100:.1f}%** of the "
                        "daily EUR spending limit used"
                    )

                    st.caption(
                        f"€{money(eur_spent)} spent out of "
                        f"€{money(limit)}"
                    )
                else:
                    st.info(
                        "A daily spending limit has not been configured."
                    )

        with right:
            with st.container(border=True):
                st.subheader("Other currency activity")

                other_currencies = {
                    key: value
                    for key, value in spending.items()
                    if key != "EUR"
                }

                if other_currencies:
                    for currency, amount in other_currencies.items():
                        st.metric(
                            f"Spent today ({currency})",
                            money(amount),
                        )
                else:
                    st.caption(
                        "No other currency activity recorded today."
                    )

        st.write("")

        # TRANSACTION ANALYTICS
        st.markdown(
            '<div class="section-label">TRANSACTION ANALYTICS</div>',
            unsafe_allow_html=True,
        )

        chart_left, chart_right = st.columns(2)

        if transactions:
            df = pd.DataFrame(transactions)

            if "timestamp" in df.columns and "amount" in df.columns:
                with chart_left:
                    with st.container(border=True):
                        st.subheader("Daily transaction volume")

                        chart_data = df.copy()

                        chart_data["timestamp"] = pd.to_datetime(
                            chart_data["timestamp"],
                            errors="coerce",
                        )

                        chart_data["amount"] = pd.to_numeric(
                            chart_data["amount"],
                            errors="coerce",
                        )

                        chart_data = chart_data.dropna(
                            subset=["timestamp", "amount"]
                        )

                        if not chart_data.empty:
                            chart_data["Date"] = (
                                chart_data["timestamp"].dt.date
                            )

                            daily = (
                                chart_data.groupby("Date")["amount"]
                                .sum()
                                .sort_index()
                            )

                            st.line_chart(
                                daily,
                                use_container_width=True,
                            )

                            st.caption(
                                "Transaction amounts grouped by date. "
                                "Uses the records returned by the ledger."
                            )
                        else:
                            st.info(
                                "No valid dated transaction records "
                                "are available for this chart."
                            )

            # TRANSACTION TYPES DONUT CHART
            with chart_right:
                with st.container(border=True):
                    st.subheader("Transaction types")

                    if "transaction_type" in df.columns:
                        type_counts = (
                            df["transaction_type"]
                            .fillna("Unknown")
                            .value_counts()
                            .reset_index()
                        )
                        type_counts.columns = ["Type", "Count"]

                        if not type_counts.empty:
                            type_counts["Type"] = (
                                type_counts["Type"]
                                .str.replace("_", " ")
                                .str.title()
                            )

                            fig = px.pie(
                                type_counts,
                                names="Type",
                                values="Count",
                                hole=0.6,
                            )

                            fig.update_layout(
                                margin=dict(t=20, b=20, l=10, r=10),
                                legend_title_text="",
                            )

                            st.plotly_chart(
                                fig,
                                use_container_width=True,
                            )
                        else:
                            st.info("No transaction types available.")
                    else:
                        st.info(
                            "Transaction type data is unavailable."
                        )

            # STATUS AND DESTINATION CHARTS
            st.write("")

            status_left, status_right = st.columns(2)

            # TRANSACTION STATUS DONUT CHART
            with status_left:
                with st.container(border=True):
                    st.subheader("Transaction status")

                    if "status" in df.columns:
                        status_counts = (
                            df["status"]
                            .fillna("Unknown")
                            .value_counts()
                            .reset_index()
                        )
                        status_counts.columns = ["Status", "Count"]

                        if not status_counts.empty:
                            status_counts["Status"] = (
                                status_counts["Status"]
                                .str.replace("_", " ")
                                .str.title()
                            )

                            fig = px.pie(
                                status_counts,
                                names="Status",
                                values="Count",
                                hole=0.6,
                            )

                            fig.update_layout(
                                margin=dict(t=20, b=20, l=10, r=10),
                                legend_title_text="",
                            )

                            st.plotly_chart(
                                fig,
                                use_container_width=True,
                            )
                        else:
                            st.info("No status data available.")
                    else:
                        st.info("Status data is unavailable.")

            # TOP PAYMENT DESTINATIONS
            with status_right:
                with st.container(border=True):
                    st.subheader("Top payment destinations")

                    if "recipient_name" in df.columns:
                        df["Destination"] = (
                            df["recipient_name"]
                            .fillna(df.get("merchant_name"))
                            .fillna("Unknown")
                        )
                    elif "merchant_name" in df.columns:
                        df["Destination"] = (
                            df["merchant_name"].fillna("Unknown")
                        )
                    else:
                        df["Destination"] = "Unknown"

                    destination_counts = (
                        df["Destination"]
                        .value_counts()
                        .head(5)
                    )

                    if not destination_counts.empty:
                        st.bar_chart(
                            destination_counts,
                            horizontal=True,
                            use_container_width=True,
                        )
                    else:
                        st.info(
                            "No destination data available."
                        )

        else:
            st.info(
                "Analytics will appear here once transactions "
                "have been recorded."
            )

        # RECENT ACTIVITY
        st.write("")
        st.markdown(
            '<div class="section-label">RECENT ACTIVITY</div>',
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.subheader("Recent transactions")

            if transactions:
                st.dataframe(
                    transaction_dataframe(transactions[:8]).drop(
                        columns=["Transaction ID"],
                        errors="ignore",
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.caption("No completed transactions yet.")


# ================================================================
# PAYMENTS
# ================================================================

elif page == "Payments":

    page_header(
        "Payments",
        "Create, review and authorise AI-generated payment proposals.",
    )

    st.markdown(
        '<div class="section-label">PAYMENT INITIATION</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.subheader("New payment")

        st.caption(
            "Describe the payment instruction in natural language. "
            "AgentGuard will generate a proposal for review."
        )

        instruction = st.text_area(
            "Payment instruction",
            placeholder=(
                "Transfer 50 EUR to an approved recipient for lunch.\n"
                "Purchase a laptop from Amazon for 850 EUR."
            ),
            height=120,
        )

        if st.button(
            "Generate payment proposal",
            type="primary",
        ):
            if instruction.strip():
                submit_instruction(instruction.strip())
            else:
                st.warning("Enter a payment instruction.")

    show_registration()

    payment = st.session_state.payment

    if payment:
        st.divider()

        if payment.get("status") == "completed":
            with st.container(border=True):
                show_receipt(payment)

        else:
            st.markdown(
                '<div class="section-label">AUTHORISATION WORKFLOW</div>',
                unsafe_allow_html=True,
            )

            st.subheader("Payment review")

            with st.container(border=True):
                show_payment(payment)

            payment_id = payment.get("payment_id")
            status = payment.get("status")

            if status == "awaiting_merchant_selection":
                st.info(
                    "Select the merchant for this purchase."
                )

                merchants = payment.get(
                    "available_merchants",
                    [],
                )

                options = {
                    (
                        f'{item["name"]} | '
                        f'{item.get("description") or "Merchant"}'
                    ): item["merchant_id"]
                    for item in merchants
                }

                if options:
                    selected = st.selectbox(
                        "Merchant",
                        list(options),
                    )

                    if st.button("Continue", type="primary"):
                        result = api(
                            "POST",
                            f"/payments/{payment_id}/select-merchant",
                            json={
                                "merchant_id": options[selected]
                            },
                        )

                        if result:
                            st.session_state.payment = result
                            st.rerun()
                else:
                    st.warning(
                        "No registered merchants are available."
                    )

            elif status == "awaiting_confirmation":
                st.warning(
                    "Review the amount and payment destination "
                    "before confirming."
                )

                confirm_col, decline_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Confirm & Pay",
                        type="primary",
                        use_container_width=True,
                    ):
                        result = api(
                            "POST",
                            f"/payments/{payment_id}/confirm",
                        )

                        if result:
                            payment.update(result)

                            if result.get("status") == "approved":
                                executed = api(
                                    "POST",
                                    f"/payments/{payment_id}/execute",
                                )

                                if executed:
                                    st.session_state.payment = executed
                            else:
                                st.session_state.payment = payment

                            st.rerun()

                with decline_col:
                    if st.button(
                        "Decline",
                        use_container_width=True,
                    ):
                        result = api(
                            "POST",
                            f"/payments/{payment_id}/decline",
                        )

                        if result:
                            payment.update(result)
                            st.session_state.payment = payment
                            st.rerun()

            elif status == "awaiting_otp":
                st.warning(
                    "Additional verification required."
                )

                st.write(
                    "This payment exceeds your automatic approval "
                    "threshold. Complete step-up verification "
                    "to authorise it."
                )

                st.info(
                    "Simulated email and SMS verification."
                )

                with st.form("otp_verification_form"):
                    otp_code = st.text_input(
                        "Six-digit verification code",
                        max_chars=6,
                        type="password",
                    )

                    verify_submitted = st.form_submit_button(
                        "Verify & Authorise",
                        type="primary",
                    )

                if verify_submitted:
                    if (
                        not otp_code.isdigit()
                        or len(otp_code) != 6
                    ):
                        st.warning(
                            "Enter a valid six-digit OTP."
                        )
                    else:
                        verified = api(
                            "POST",
                            f"/payments/{payment_id}/verify-otp",
                            json={"code": otp_code},
                        )

                        if verified:
                            executed = api(
                                "POST",
                                f"/payments/{payment_id}/execute",
                            )

                            if executed:
                                st.session_state.payment = executed
                                st.rerun()

                        else:
                            error = (
                                st.session_state.last_api_error
                                or {}
                            )
                            detail = str(
                                error.get("detail", "")
                            )

                            if (
                                "Maximum attempts reached"
                                in detail
                            ):
                                payment["status"] = "rejected"
                                st.session_state.payment = payment
                                st.rerun()

            elif status == "approved":
                st.success(
                    "Payment approved and ready for execution."
                )

                if st.button(
                    "Execute payment",
                    type="primary",
                ):
                    result = api(
                        "POST",
                        f"/payments/{payment_id}/execute",
                    )

                    if result:
                        st.session_state.payment = result
                        st.rerun()

            elif status in {
                "rejected",
                "declined_by_user",
            }:
                st.error(
                    "This payment was not authorised."
                )

                decision = payment.get("decision")

                if isinstance(decision, dict):
                    for reason in decision.get("reasons", []):
                        st.write(f"- {reason}")

            elif status == "integrity_check_failed":
                st.error(
                    "Payment integrity verification failed. "
                    "Execution has been blocked."
                )

            if st.button("Clear payment"):
                st.session_state.payment = None
                st.rerun()


# ================================================================
# MANAGEMENT
# ================================================================

elif page == "Management":

    page_header(
        "Management",
        "Manage approved recipients, merchants and spending controls.",
    )

    recipients_tab, merchants_tab, policies_tab = st.tabs(
        [
            "Recipients",
            "Merchants",
            "Spending policies",
        ]
    )

    # RECIPIENTS
    with recipients_tab:
        st.subheader("Approved recipients")

        data = api("GET", "/recipients")
        recipients = (
            data.get("recipients", [])
            if data
            else []
        )

        if recipients:
            recipient_rows = [
                {
                    "Name": item.get("name", "-"),
                    "IBAN": item.get("iban", "-"),
                    "Recipient ID": item.get("recipient_id", "-"),
                }
                for item in recipients
            ]

            st.dataframe(
                pd.DataFrame(recipient_rows),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("**Manage recipients**")

            for recipient in recipients:
                rid = recipient.get("recipient_id")

                with st.expander(
                    recipient.get("name", "Recipient")
                ):
                    st.write(
                        f'IBAN: {recipient.get("iban", "-")}'
                    )

                    if st.button(
                        "Delete recipient",
                        key=f"recipient_{rid}",
                    ):
                        result = api(
                            "DELETE",
                            f"/recipients/{rid}",
                        )

                        if result is not None:
                            st.rerun()

        else:
            st.info(
                "No approved recipients registered."
            )

        with st.expander("Add a recipient"):
            with st.form("add_recipient"):
                name = st.text_input("Recipient name")
                iban = st.text_input("IBAN")

                submitted = st.form_submit_button(
                    "Add recipient",
                    type="primary",
                )

            if submitted:
                result = api(
                    "POST",
                    "/recipients",
                    json={
                        "name": name.strip(),
                        "iban": iban.strip(),
                    },
                )

                if result:
                    st.success("Recipient registered.")
                    st.rerun()

    # MERCHANTS
    with merchants_tab:
        st.subheader("Registered merchants")

        data = api("GET", "/merchants")
        merchants = (
            data.get("merchants", [])
            if data
            else []
        )

        if merchants:
            merchant_rows = [
                {
                    "Name": item.get("name", "-"),
                    "Description": item.get(
                        "description",
                        "-",
                    ) or "-",
                    "Merchant ID": item.get(
                        "merchant_id",
                        "-",
                    ),
                }
                for item in merchants
            ]

            st.dataframe(
                pd.DataFrame(merchant_rows),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("**Manage merchants**")

            for merchant in merchants:
                mid = merchant.get("merchant_id")

                with st.expander(
                    merchant.get("name", "Merchant")
                ):
                    st.write(
                        merchant.get("description") or "-"
                    )

                    if st.button(
                        "Delete merchant",
                        key=f"merchant_{mid}",
                    ):
                        result = api(
                            "DELETE",
                            f"/merchants/{mid}",
                        )

                        if result is not None:
                            st.rerun()

        else:
            st.info("No merchants registered.")

        with st.expander("Register a merchant"):
            with st.form("add_merchant"):
                name = st.text_input("Merchant name")
                description = st.text_input("Description")

                submitted = st.form_submit_button(
                    "Register merchant",
                    type="primary",
                )

            if submitted:
                result = api(
                    "POST",
                    "/merchants",
                    json={
                        "name": name.strip(),
                        "description": description.strip() or None,
                    },
                )

                if result:
                    st.success("Merchant registered.")
                    st.rerun()

    # POLICIES
    with policies_tab:
        st.subheader("Spending policies")

        settings = api("GET", "/policies")

        if settings:
            policy_col1, policy_col2 = st.columns(2)

            with policy_col1:
                st.metric(
                    "Maximum transaction amount",
                    f'€{money(settings["max_transaction_amount"])}',
                )

            with policy_col2:
                st.metric(
                    "OTP verification threshold",
                    f'€{money(settings["approval_threshold"])}',
                )

            with st.container(border=True):
                st.markdown("**Configure spending controls**")

                with st.form("update_policies"):
                    maximum = st.number_input(
                        "Maximum transaction amount (EUR)",
                        min_value=0.01,
                        value=float(
                            settings["max_transaction_amount"]
                        ),
                        step=10.0,
                    )

                    threshold = st.number_input(
                        "OTP verification threshold (EUR)",
                        min_value=0.01,
                        value=float(
                            settings["approval_threshold"]
                        ),
                        step=10.0,
                    )

                    daily_limit = st.number_input(
                        "Daily spending limit (EUR)",
                        min_value=0.01,
                        value=float(
                            settings["daily_spending_limit"]
                        ),
                        step=50.0,
                    )

                    submitted = st.form_submit_button(
                        "Save policies",
                        type="primary",
                    )

                if submitted:
                    if threshold > maximum:
                        st.error(
                            "The OTP verification threshold cannot "
                            "exceed the maximum transaction amount."
                        )
                    else:
                        result = api(
                            "PUT",
                            "/policies",
                            json={
                                "max_transaction_amount": maximum,
                                "approval_threshold": threshold,
                                "daily_spending_limit": daily_limit,
                            },
                        )

                        if result:
                            st.success("Policies updated.")
                            st.rerun()


# ================================================================
# ACTIVITY AND SECURITY
# ================================================================

elif page == "Activity":

    page_header(
        "Activity & Security",
        "Review transaction records, audit events and payment integrity.",
    )

    history = api("GET", "/ledger")
    transactions = (
        history.get("transactions", [])
        if isinstance(history, dict)
        else []
    )

    # ACTIVITY METRICS
    st.markdown(
        '<div class="section-label">ACTIVITY OVERVIEW</div>',
        unsafe_allow_html=True,
    )

    total_transactions = len(transactions)

    completed_transactions = sum(
        1
        for item in transactions
        if item.get("status") == "completed"
    )

    other_transactions = (
        total_transactions - completed_transactions
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total transactions",
        f"{total_transactions:,}",
    )

    col2.metric(
        "Completed",
        f"{completed_transactions:,}",
    )

    col3.metric(
        "Other statuses",
        f"{other_transactions:,}",
    )

    st.divider()

    # TRANSACTION HISTORY
    st.subheader("Transaction history")

    if transactions:
        st.dataframe(
            transaction_dataframe(transactions),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No transactions found.")

    st.divider()

    # AUDIT TRAIL
    st.subheader("Audit trail")

    st.caption(
        "Retrieve the audit events associated with a payment reference."
    )

    with st.container(border=True):
        payment_id = st.text_input(
            "Payment reference",
            key="audit_payment_id",
        )

        if st.button(
            "View audit trail",
            type="primary",
        ):
            if payment_id.strip():
                audit = api(
                    "GET",
                    f"/payments/{payment_id.strip()}/audit",
                )

                if audit is not None:
                    if isinstance(audit, list):
                        if audit:
                            st.dataframe(
                                pd.DataFrame(audit),
                                use_container_width=True,
                                hide_index=True,
                            )
                        else:
                            st.info(
                                "No audit events found for this payment."
                            )
                    else:
                        st.json(audit)
            else:
                st.warning("Enter a payment reference.")

    st.divider()

    # SECURITY DEMONSTRATION
    st.subheader("Payment integrity demonstration")

    st.caption(
        "Demonstrate that changing a stored payment amount without "
        "updating its HMAC fingerprint is detected."
    )

    with st.container(border=True):
        st.markdown("**Tampering simulation**")

        tamper_id = st.text_input(
            "Payment reference to tamper with",
            key="tamper_payment_id",
        )

        if st.button(
            "Run tampering demonstration",
            type="primary",
        ):
            if tamper_id.strip():
                result = api(
                    "POST",
                    f"/demo/payments/{tamper_id.strip()}/tamper",
                )

                if result:
                    st.success(
                        "Tampering demonstration completed."
                    )

                    st.table([
                        {
                            "Field": key.replace(
                                "_",
                                " ",
                            ).title(),
                            "Value": str(value),
                        }
                        for key, value in result.items()
                    ])
            else:
                st.warning("Enter a payment reference.")