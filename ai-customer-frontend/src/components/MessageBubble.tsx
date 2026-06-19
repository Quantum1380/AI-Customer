import { Bot, User, Sparkles, Database, Search } from 'lucide-react';
import type { Message } from '../types/message';
import { getRouteLabel, getSourceLabel, getRouteColor, getSourceColor } from '../types/message';

interface MessageBubbleProps {
  message: Message;
}

const RouteIcon = ({ route }: { route: string }) => {
  if (route === 'faq_direct') return <Search className="w-3 h-3" />;
  if (route === 'data_fetcher') return <Database className="w-3 h-3" />;
  return <Sparkles className="w-3 h-3" />;
};

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user';

  return (
    <div
      className={`flex gap-3 mb-6 animate-slide-up ${
        isUser ? 'flex-row-reverse' : 'flex-row'
      }`}
    >
      {/* Avatar */}
      <div
        className={`flex-shrink-0 w-9 h-9 rounded-full flex items-center justify-center shadow-sm ${
          isUser
            ? 'bg-gradient-to-br from-blue-500 to-blue-600'
            : 'bg-gradient-to-br from-violet-500 to-purple-600'
        }`}
      >
        {isUser ? (
          <User className="w-5 h-5 text-white" />
        ) : (
          <Bot className="w-5 h-5 text-white" />
        )}
      </div>

      {/* Message content */}
      <div
        className={`flex flex-col max-w-[75%] ${
          isUser ? 'items-end' : 'items-start'
        }`}
      >
        <div
          className={`px-4 py-3 rounded-2xl shadow-sm ${
            isUser
              ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white rounded-tr-sm'
              : 'bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-100 rounded-tl-sm border border-gray-100 dark:border-gray-700'
          }`}
        >
          <p className="text-sm leading-relaxed whitespace-pre-wrap break-words">
            {message.content}
          </p>
        </div>

        {/* Metadata for assistant messages */}
        {!isUser && (
          <div className="flex flex-wrap gap-2 mt-2 text-xs">
            {/* 路由决策标签 */}
            {message.route && (
              <span
                className={`flex items-center gap-1 px-2 py-0.5 rounded-full font-medium ${getRouteColor(message.route)}`}
              >
                <RouteIcon route={message.route} />
                {getRouteLabel(message.route)}
              </span>
            )}
            {/* 检索来源标签 */}
            {message.retrieval_sources?.map((source) => (
              <span
                key={source}
                className={`px-2 py-0.5 rounded-full font-medium ${getSourceColor(source)}`}
              >
                {getSourceLabel(source)}
              </span>
            ))}
            {/* 延迟 */}
            {message.latency_ms !== undefined && (
              <span className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 dark:bg-gray-700/50 dark:text-gray-400 font-mono">
                {message.latency_ms.toFixed(0)}ms
              </span>
            )}
          </div>
        )}

        <span className="text-xs text-gray-400 dark:text-gray-500 mt-1">
          {message.timestamp.toLocaleTimeString('zh-CN', {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </span>
      </div>
    </div>
  );
}
