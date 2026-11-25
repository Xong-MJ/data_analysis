from flask import Flask
from flask_restx import Api, Resource
import pandas as pd

app = Flask(__name__, static_url_path="")
app.config["RESTX_JSON"] = {"ensure_ascii": False}
api = Api(app, doc="/api/docs", prefix="/api")
ns = api.namespace("sales")

sales = pd.read_csv("sales_clean.csv")                   # 1004 줄. 켜질 때 한 번


@ns.route("/by/region")
class ByRegion(Resource):
    def get(self):
        """지역마다 매출 합계"""
        g = sales.groupby("region")["total_sales"].sum()  # 6장 그대로. 다섯 줄이 됨
        return {"labels": g.index.tolist(),              # ["광주", "대구", ...]
                "values": g.round().tolist()}            # [2602258777, ...]
