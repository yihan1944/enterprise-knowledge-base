"use client";

import { useState, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import api from "@/lib/api";
import { isLoggedIn, getUser, removeToken } from "@/lib/auth";

interface ChatSession {
  id: string;
  title: string;
  knowledge_base_id: string;
  created_at: string;
}

interface KnowledgeBase {
  id: string;
  name: string;
}

export default function ChatListPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const kbId = searchParams.get("kb");
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [selectedKb, setSelectedKb] = useState("");
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const user = getUser();

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    loadData();
  }, []);

  // 自动创建会话：如果 URL 带 kb 参数，直接创建会话并跳转
  useEffect(() => {
    if (kbId && kbs.length > 0 && !loading) {
      handleCreateSession(kbId);
    }
  }, [kbId, kbs, loading]);

  const loadData = async () => {
    try {
      const [sessionsRes, kbsRes] = await Promise.all([
        api.get("/chat/sessions"),
        api.get("/knowledge-bases"),
      ]);
      setSessions(sessionsRes.data);
      setKbs(kbsRes.data);
      if (kbsRes.data.length > 0 && !selectedKb) {
        setSelectedKb(kbsRes.data[0].id);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSession = async (kb?: string) => {
    const targetKb = kb || selectedKb;
    if (!targetKb) {
      alert("请先选择一个知识库");
      return;
    }
    setCreating(true);
    try {
      const res = await api.post("/chat/sessions", {
        knowledge_base_id: targetKb,
      });
      router.push(`/chat/${res.data.id}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || "创建失败");
      setCreating(false);
    }
  };

  const handleDeleteSession = async (id: string) => {
    if (!confirm("确定要删除此会话吗？")) return;
    try {
      await api.delete(`/chat/sessions/${id}`);
      loadData();
    } catch (err: any) {
      alert(err.response?.data?.detail || "删除失败");
    }
  };

  const handleLogout = () => {
    removeToken();
    router.push("/login");
  };

  // 如果带 kb 参数，显示创建中状态
  if (kbId && creating) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-gray-500">正在创建对话...</div>
      </div>
    );
  }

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
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/knowledge-bases")}
              className="text-gray-500 hover:text-gray-700"
            >
              ← 知识库
            </button>
            <h1 className="text-xl font-bold">对话</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">{user?.username}</span>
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
      <main className="max-w-3xl mx-auto px-4 py-8">
        {/* New session */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h2 className="font-semibold mb-4">新建对话</h2>
          <div className="flex gap-4 items-end">
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                选择知识库
              </label>
              <select
                value={selectedKb}
                onChange={(e) => setSelectedKb(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">请选择</option>
                {kbs.map((kb) => (
                  <option key={kb.id} value={kb.id}>
                    {kb.name}
                  </option>
                ))}
              </select>
            </div>
            <button
              onClick={() => handleCreateSession()}
              disabled={creating || !selectedKb}
              className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              {creating ? "创建中..." : "开始对话"}
            </button>
          </div>
        </div>

        {/* Session list */}
        <h2 className="text-lg font-semibold mb-4">历史会话</h2>
        {sessions.length === 0 ? (
          <div className="text-center text-gray-500 py-8">
            还没有会话，点击上方按钮开始
          </div>
        ) : (
          <div className="space-y-2">
            {sessions.map((session) => {
              const kb = kbs.find((k) => k.id === session.knowledge_base_id);
              return (
                <div
                  key={session.id}
                  className="bg-white rounded-lg shadow-sm p-4 flex items-center justify-between hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => router.push(`/chat/${session.id}`)}
                >
                  <div>
                    <div className="font-medium">{session.title}</div>
                    <div className="text-sm text-gray-400 mt-1">
                      {kb?.name || "未知知识库"} ·{" "}
                      {new Date(session.created_at).toLocaleString("zh-CN")}
                    </div>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                    className="text-red-400 hover:text-red-600 text-sm"
                  >
                    删除
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
