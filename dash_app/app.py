from flask import Flask, request
from flask_restx import Api, Resource
import pandas as pd

app = Flask(__name__, static_url_path="")
app.config["RESTX_JSON"] = {"ensure_ascii": False}
api = Api(app, version="1.0", title="Sales API",
          description="sales_clean.csv 를 모아서 (groupby) 그래프가 받는 모양의 JSON 으로 준다. 8장 API + 기간 필터 + 숫자 카드용 /summary + 표용 /recent",
          doc="/api/docs", prefix="/api")
ns = api.namespace("sales", description="판매 집계")

sales = pd.read_csv("sales_clean.csv", parse_dates=["order_date"])
sales["month"] = sales["order_date"].dt.strftime("%Y-%m")

FILTER_DOC = {"region": "지역 (없으면 전체)", "category": "카테고리 (없으면 전체)",
              "from": "시작일 YYYY-MM-DD (없으면 처음부터)", "to": "끝일 YYYY-MM-DD (없으면 끝까지)"}


def filtered():
    """?region=부산&category=식품&from=2024-01-01&to=2024-12-31 처럼 오면 그 줄만."""
    df = sales
    for col in ("region", "category"):
        v = request.args.get(col)
        if v:
            df = df[df[col] == v]
    v = request.args.get("from")                          # 9장에서 더한 것 : 기간
    if v:
        df = df[df["order_date"] >= v]
    v = request.args.get("to")
    if v:
        df = df[df["order_date"] <= v]
    return df


@ns.route("/summary")
class Summary(Resource):
    @ns.doc(params=FILTER_DOC)
    def get(self):
        """숫자 카드에 넣을 값 4개 : 총매출 · 주문 건수 · 반품 비율(%) · 평균 만족도"""
        df = filtered()
        if len(df) == 0:
            return {"total": 0, "count": 0, "return_rate": 0, "satisfaction": 0}
        return {"total": round(df["total_sales"].sum()),
                "count": int(len(df)),
                "return_rate": round((df["status"] == "반품").mean() * 100, 1),
                "satisfaction": round(df["satisfaction"].mean(), 2)}


@ns.route("/monthly")
class Monthly(Resource):
    @ns.doc(params=FILTER_DOC)
    def get(self):
        """달마다 매출 합계"""
        g = filtered().groupby("month")["total_sales"].sum().round()
        return {"labels": g.index.tolist(), "values": g.tolist()}


@ns.route("/by/<string:column>")
class By(Resource):
    @ns.doc(params=dict(FILTER_DOC, column="region · category · satisfaction · status · customer_gender"))
    def get(self, column):
        """열 하나의 값마다 매출 합계와 건수"""
        g = filtered().groupby(column)["total_sales"].agg(["sum", "count"])
        return {"labels": [str(i) for i in g.index],
                "values": g["sum"].round().tolist(),
                "counts": g["count"].tolist()}


@ns.route("/return_rate")
class ReturnRate(Resource):
    @ns.doc(params=FILTER_DOC)
    def get(self):
        """만족도 (1 ~ 5) 마다 반품 비율 (%)"""
        df = filtered()
        g = (df["status"] == "반품").groupby(df["satisfaction"]).mean() * 100
        return {"labels": [str(int(i)) for i in g.index], "values": g.round(1).tolist()}


@ns.route("/recent")
class Recent(Resource):
    @ns.doc(params=dict(FILTER_DOC, n="줄 수 (기본 10)"))
    def get(self):
        """최근 주문 n 건 (표에 넣는 용도 : 줄마다 사전 하나)"""
        n = int(request.args.get("n", 10))
        df = filtered().sort_values("order_date", ascending=False).head(n)
        rows = df[["order_date", "region", "category", "quantity", "total_sales", "satisfaction", "status"]].copy()
        rows["order_date"] = rows["order_date"].dt.strftime("%Y-%m-%d")
        rows["total_sales"] = rows["total_sales"].round().astype(int)
        # 만족도가 빈 줄은 0 으로. 그대로 두면 NaN 이 JSON 에 들어가 브라우저가 읽지 못함 (zip 원본에서 고친 줄)
        rows["satisfaction"] = rows["satisfaction"].fillna(0).astype(int)
        return rows.to_dict(orient="records")           # [{"order_date": ..., "region": ..., ...}, ...]


@ns.route("/pivot")
class Pivot(Resource):
    def get(self):
        """지역 × 카테고리 매출 합계 (표 모양)"""
        p = sales.pivot_table(index="region", columns="category",
                              values="total_sales", aggfunc="sum").round()
        return {"rows": p.index.tolist(), "cols": p.columns.tolist(),
                "values": p.values.tolist()}


@app.route("/")
def index():
    return app.send_static_file("index.html")
