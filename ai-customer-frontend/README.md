# AI 智能客服 - 前端

基于 React + TypeScript + Vite + Tailwind CSS 的现代化智能客服前端应用。

## ✨ 特性

- 🎨 **优美的 UI 设计** - 渐变色、动画效果、深色模式支持
- 💬 **实时对话体验** - 流畅的消息发送与接收
- 🏷️ **智能标签展示** - 意图识别、数据来源、响应时间可视化
- 📱 **响应式设计** - 完美适配桌面和移动端
- 🔄 **会话管理** - 支持多轮对话上下文保持
- ⚡ **高性能** - Vite 构建，快速热更新

## 🚀 快速开始

### 环境要求

- Node.js 18+
- npm 或 yarn

### 安装依赖

```bash
npm install
```

### 配置环境变量

复制 `.env.example` 为 `.env`:

```bash
cp .env.example .env
```

根据后端服务地址修改 `VITE_API_URL`:

```env
# 如果后端通过 docker-compose nginx 负载均衡启动 (推荐)
VITE_API_URL=http://localhost:8080

# 如果本地直接启动 uvicorn
VITE_API_URL=http://localhost:8000
```

### 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:5173

开发模式下会通过 Vite proxy 自动转发 API 请求,无需担心 CORS。

## 📦 生产构建

```bash
npm run build
```

构建产物在 `dist/` 目录,可直接部署到任何静态托管服务。

### 预览生产构建

```bash
npm run preview
```

## 🎯 功能展示

### 主要功能

1. **智能对话**
   - 订单查询
   - 物流查询
   - 退款查询
   - 商品查询
   - 常见问题解答
   - 闲聊

2. **元数据展示**
   - 意图标签 (颜色编码)
   - 数据来源 (SQL/向量/混合)
   - 响应延迟监控

3. **用户体验**
   - 快捷问题建议
   - 消息重试机制
   - 新对话功能
   - 打字动画
   - 平滑滚动

## 🏗️ 技术栈

- **框架**: React 18 + TypeScript
- **构建工具**: Vite 6
- **样式**: Tailwind CSS 3
- **图标**: Lucide React
- **HTTP 客户端**: Axios
- **代码规范**: ESLint

## 📁 项目结构

```
src/
├── api/
│   └── client.ts          # API 客户端封装
├── components/
│   ├── ChatContainer.tsx  # 主聊天容器
│   ├── ChatInput.tsx      # 消息输入框
│   └── MessageBubble.tsx  # 消息气泡
├── types/
│   └── message.ts         # 消息类型定义
├── App.tsx                # 根组件
├── main.tsx               # 入口文件
└── index.css              # 全局样式
```

## 🎨 UI 设计

- **配色方案**: Violet/Purple 主题 + 深色模式
- **动画**: Tailwind 自定义动画 (fade-in, slide-up, typing)
- **布局**: Flexbox + 响应式设计
- **可访问性**: ARIA 标签支持

## 🔧 开发说明

### 添加新功能

1. 在 `src/api/client.ts` 中添加 API 接口
2. 在 `src/types/` 中定义类型
3. 在 `src/components/` 中创建组件

### 自定义主题

修改 `tailwind.config.js` 中的 `theme.extend` 配置。

## 📝 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `VITE_API_URL` | 后端 API 地址 | `http://localhost:8080` |

## 🤝 与后端集成

确保后端服务已启动:

```bash
# 在后端项目目录
cd ../ai-customer-service
docker compose up -d

# 或本地启动
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📸 截图

### 聊天界面
- 渐变色主题
- 消息气泡动画
- 意图和数据源标签
- 响应时间显示

### 欢迎页
- 快捷问题建议
- 优美的启动动画

## 📄 License

MIT
