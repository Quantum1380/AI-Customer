export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  route?: string;
  retrieval_sources?: string[];
  latency_ms?: number;
}

export const getRouteLabel = (route: string): string => {
  const labels: Record<string, string> = {
    faq_direct: 'FAQ精准匹配',
    data_fetcher: '数据库查询',
    llm_agent: 'AI智能回答',
  };
  return labels[route] || route;
};

export const getSourceLabel = (source: string): string => {
  const labels: Record<string, string> = {
    faq: 'FAQ知识库',
    product: '商品目录',
  };
  return labels[source] || source;
};

export const getRouteColor = (route: string): string => {
  const colors: Record<string, string> = {
    faq_direct: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
    data_fetcher: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
    llm_agent: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  };
  return colors[route] || 'bg-gray-100 text-gray-600 dark:bg-gray-700/30 dark:text-gray-400';
};

export const getSourceColor = (source: string): string => {
  const colors: Record<string, string> = {
    faq: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-300',
    product: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300',
  };
  return colors[source] || 'bg-gray-100 text-gray-600 dark:bg-gray-700/30 dark:text-gray-400';
};
