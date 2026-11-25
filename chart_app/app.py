from flask import Flask, request
from flask_restx import Api, Resource
import pandas as pd

app = Flask(__name__, static_url_path="")
app.config["RESTX_JSON"] = {"ensure_ascii": False}
api = Api(app, version="1.0", title="Sales Chart API",
          description="sales_clean.csv 를 모아서 (groupby) 차트가 원하는 모양의 JSON 으로 준다",
          doc="/api/docs", prefix="/api")
ns = api.namespace("sales", description="판매 집계")

sales = pd.read_csv("sales_clean.csv", parse_dates=["order_date"])
sales["month"] = sales["order_date"].dt.strftime("%Y-%m")      # 2023-01 처럼


def filtered():
    """?region=부산&category=식품 처럼 query string 이 오면 그 줄만 남긴다."""
    df = sales
    for col in ("region", "category"):
        v = request.args.get(col)
        if v:
            df = df[df[col] == v]
    return df


@ns.route("/monthly")
class Monthly(Resource):
    @ns.doc(params={"region": "지역 (없으면 전체)", "category": "카테고리 (없으면 전체)"})
    def get(self):
        """달마다 매출 합계"""
        g = filtered().groupby("month")["total_sales"].sum().round()
        return {"labels": g.index.tolist(), "values": g.tolist()}


@ns.route("/by/<string:column>")
class By(Resource):
    @ns.doc(params={"column": "region · category · satisfaction · status · customer_gender",
                    "region": "지역 (없으면 전체)", "category": "카테고리 (없으면 전체)"})
    def get(self, column):
        """열 하나의 값마다 매출 합계와 건수"""
        g = filtered().groupby(column)["total_sales"].agg(["sum", "count"])
        return {"labels": [str(i) for i in g.index],
                "values": g["sum"].round().tolist(),
                "counts": g["count"].tolist()}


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
