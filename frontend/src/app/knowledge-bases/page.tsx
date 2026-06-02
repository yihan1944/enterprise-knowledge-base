"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import api from "@/lib/api";
import { isLoggedIn, getUser, removeToken } from "@/lib/auth";

interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  department: string;
  document_count: number;
  created_at: string;
}

export default function KnowledgeBasesPage() {
  const router = useRouter();
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(true);
  const user = getUser();

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    loadKbs();
  }, []);

  const loadKbs = async () => {
    try {
      const res = await api.get("/knowledge-bases");
      setKbs(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/knowledge-bases", { name, description });
      setName("");
      setDescription("");
      setShowCreate(false);
      loadKbs();
    } catch (err: any) {
      alert(err.response?.data?.detail || "创建失败");
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("确定要删除此知识库吗？")) return;
    try {
      await api.delete(`/knowledge-bases/${id}`);
      loadKbs();
    } catch (err: any) {
      alert(err.response?.data?.detail || "删除失败");
    }
  };

  const handleLogout = () => {
    removeToken();
    router.push("/login");
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <h1 className="text-xl font-bold">企业知识库</h1>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">
              {user?.username} ({user?.department || "未设置部门"})
            </span>
            <button
              onClick={() => router.push("/chat")}
              className="text-sm text-blue-600 hover:underline"
            >
              对话历史
            </button>
            <button
              onClick={handleLogout}
              className="text-sm text-gray-500 hover:text-gray-700"
            >
              退出
            </button>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-lg font-semibold">我的知识库</h2>
          <div className="flex gap-2">
            <button
              onClick={() => router.push("/chat")}
              className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
            >
              💬 开始提问
            </button>
            <button
              onClick={() => setShowCreate(true)}
              className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
            >
              + 创建知识库
            </button>
          </div>
        </div>

        {/* Create form */}
        {showCreate && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <h3 className="font-semibold mb-4">创建新知识库</h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  名称
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                  placeholder="例如：财务制度文档"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  描述
                </label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  rows={3}
                  placeholder="可选"
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                >
                  创建
                </button>
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
                >
                  取消
                </button>
              </div>
            </form>
          </div>
        )}

        {/* KB list */}
        {kbs.length === 0 ? (
          <div className="text-center text-gray-500 py-12">
            还没有知识库，点击上方按钮创建一个
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {kbs.map((kb) => (
              <div
                key={kb.id}
                className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow cursor-pointer"
                onClick={() => router.push(`/knowledge-bases/${kb.id}`)}
              >
                <h3 className="font-semibold text-lg mb-2">{kb.name}</h3>
                {kb.description && (
                  <p className="text-gray-500 text-sm mb-4 line-clamp-2">
                    {kb.description}
                  </p>
                )}
                <div className="flex justify-between items-center text-sm text-gray-400">
                  <span>{kb.document_count} 个文档</span>
                  <span>
                    {new Date(kb.created_at).toLocaleDateString("zh-CN")}
                  </span>
                </div>
                <div className="mt-4 flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      router.push(`/chat?kb=${kb.id}`);
                    }}
                    className="flex-1 py-1.5 bg-blue-50 text-blue-600 rounded text-sm hover:bg-blue-100"
                  >
                    开始对话
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(kb.id);
                    }}
                    className="px-3 py-1.5 text-red-500 text-sm hover:bg-red-50 rounded"
                  >
                    删除
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
