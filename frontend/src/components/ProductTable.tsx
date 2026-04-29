import { Link } from "react-router-dom";

import type { ProductSummary } from "../api/types";
import { RiskBadge } from "./RiskBadge";

export function ProductTable({ items }: { items: ProductSummary[] }) {
  return (
    <div className="panel">
      <div className="panel-title-row">
        <h2>筛选结果列表</h2>
        <span className="panel-caption">保留原项目的商品列表视图，方便快速切到单商品详情页</span>
      </div>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>商品 ID</th>
              <th>类目</th>
              <th>风险等级</th>
              <th>综合分</th>
              <th>评论数</th>
              <th>宣传文案</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.product_id}>
                <td>
                  <Link to={`/products/${item.product_id}`}>{item.product_id}</Link>
                </td>
                <td>{item.cat || "-"}</td>
                <td>
                  <RiskBadge level={item.risk_level} />
                </td>
                <td>{item.total_score.toFixed(3)}</td>
                <td>{item.review_count}</td>
                <td className="ellipsis">{item.promo_text || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
