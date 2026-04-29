import { lazy } from "react";
import { createBrowserRouter } from "react-router-dom";

import { Layout } from "../components/Layout";

const HomePage = lazy(() => import("../pages/HomePage").then((module) => ({ default: module.HomePage })));
const DashboardPage = lazy(() => import("../pages/DashboardPage").then((module) => ({ default: module.DashboardPage })));
const ReportCenterPage = lazy(() =>
  import("../pages/ReportCenterPage").then((module) => ({ default: module.ReportCenterPage }))
);
const ProductDetailPage = lazy(() =>
  import("../pages/ProductDetailPage").then((module) => ({ default: module.ProductDetailPage }))
);

export const router = createBrowserRouter([
  {
    path: "/",
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "dashboard", element: <DashboardPage /> },
      { path: "report-center", element: <ReportCenterPage /> },
      { path: "products/:productId", element: <ProductDetailPage /> }
    ]
  }
]);
