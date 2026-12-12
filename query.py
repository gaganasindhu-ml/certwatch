"""Answer structured questions from the certificate table."""

import pandas as pd

df = pd.read_csv("certs.csv")
suppliers = pd.read_csv("suppliers.csv")

COLS = ["supplier_id", "supplier_name", "cert_type", "expiry_date", "status"]


def find_certs(cert_type=None, status=None, supplier_id=None, within_days=None):
    out = df
    if cert_type:
        out = out[out["cert_type"] == cert_type]
    if status:
        out = out[out["status"] == status]
    if supplier_id:
        out = out[out["supplier_id"] == supplier_id]
    if within_days is not None:
        out = out[(out["days_to_expiry"] >= 0) & (out["days_to_expiry"] <= within_days)]
    return out[COLS]

def answer_table(q):
    ql = q.lower()
    sup = supplier_in(q)

    if "lack" in ql or "without" in ql or "has no" in ql:
        have = set(df[df["cert_type"] == "ISO 9001:2015"]["supplier_id"])
        return sorted(set(df["supplier_id"]) - have)
    if "expired" in ql:
        return df[df["status"] == "EXPIRED"]
    if "soon" in ql or "90 days" in ql or "ninety days" in ql:
        return df[df["status"] == "EXPIRING SOON"]
    if "valid" in ql:
        out = df[df["status"] == "VALID"]
        if "9001" in ql:
            out = out[out["cert_type"] == "ISO 9001:2015"]
        if "iatf" in ql or "16949" in ql:
            out = out[out["cert_type"] == "IATF 16949:2016"]
        if sup:
            out = out[out["supplier_id"] == sup]
        return out
    return None



def table_ids(result):
    """Supplier ids from whatever answer_table returned."""
    if result is None:
        return []
    if isinstance(result, list):
        return result
    return result["supplier_id"].tolist()

def supplier_in(q):
    """Which supplier does this question name, if any?"""
    ql = q.lower()
    for _, s in suppliers.iterrows():
        if s["supplier_name"].lower() in ql or s["supplier_id"].lower() in ql:
            return s["supplier_id"]
    return None



if __name__ == "__main__":
    print(find_certs(status="EXPIRED"))
    print(find_certs(within_days=90))
    print(answer_table("Which suppliers lack an ISO 9001 certificate?"))
