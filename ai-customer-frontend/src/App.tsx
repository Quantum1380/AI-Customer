import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import { AppLayout, GuestGuard } from './components/Layout';
import { MallLayout } from './components/MallLayout';
import { LoginPage } from './pages/Login';
import { RegisterPage } from './pages/Register';
import { ChatPage } from './pages/Chat';
import { UserCenterPage } from './pages/UserCenter';
import { MallPage } from './pages/Mall';
import { ProductDetailPage } from './pages/ProductDetail';
import { CheckoutPage } from './pages/Checkout';
import './App.css';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* 公开路由（未登录才能访问） */}
          <Route element={<GuestGuard />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>

          {/* 受保护路由 — 侧边栏布局（客服、用户中心） */}
          <Route element={<AppLayout />}>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/user" element={<UserCenterPage />} />
          </Route>

          {/* 受保护路由 — 商城独立布局（无侧边栏） */}
          <Route element={<MallLayout />}>
            <Route path="/mall" element={<MallPage />} />
            <Route path="/mall/product/:id" element={<ProductDetailPage />} />
            <Route path="/mall/checkout" element={<CheckoutPage />} />
          </Route>

          {/* 默认重定向 */}
          <Route path="*" element={<Navigate to="/chat" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
