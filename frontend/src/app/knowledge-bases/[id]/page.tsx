"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter, useParams } from "next/navigation";
import api from "@/lib/api";
import { isLoggedIn } from "@/lib/auth";

interface Document {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  error_message: string | null;
  created_at: string;
}

const STATUS_LABELS: Record<string, { text: string; color: string }> = {
  pending: { text: "等待中", "color": "text-gray-500" },
  parsing: { text: "解析中", color: "text-blue-500" },
  chunking: { text: "切片中", color: "text-blue-500" },
  indexing: { text: "索引中", color: "text-blue-500" },
  ready: { text: "就绪", color: "text-green-600" },
  failed: { text: "失败", color: "text-red-500" },
};

export default function KnowledgeBaseDetailPage() {
  const router = useRouter();
  const params = useParams();
  const kbId = params.id as string;
  const [docs, setDocs] = useState<Document[]>([]);
  const [kbName, setKbName] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    loadData();
  }, []);

  // Auto-refresh while documents are processing
  useEffect(() => {
    const hasProcessing = docs.some(
      (d) => !["ready", "failed"].includes(d.status)
    );
    if (!hasProcessing) return;

    const timer = setInterval(loadData, 3000);
    return () => clearInterval(timer);
  }, [docs]);

  const loadData = async () => {
    try {
      const [kbRes, docsRes] = await Promise.all([
        api.get(`/knowledge-bases/${kbId}`),
        api.get(`/knowledge-bases/${kbId}/documents`),
      ]);
      setKbName(kbRes.data.name);
      setDocs(docsRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);

    for (const file of Array.from(files)) {
      const formData = new FormData();
      formData.append("file", file);
      try {
        await api.post(`/knowledge-bases/${kbId}/documents`, formData, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      } catch (err: any) {
        alert(`上传 ${file.filename} 失败: ${err.response?.data?.detail || err.message}`);
      }
    }

    setUploading(false);
    loadData();
  };

  const handleDelete = async (docId: string) => {
    if (!confirm("确定要删除此文档吗？")) return;
    try {
      await api.delete(`/knowledge-bases/${kbId}/documents/${docId}`);
      loadData();
    } catch (err: any) {
      alert(err.response?.data?.detail || "删除失败");
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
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
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center gap-4">
          <button
            onClick={() => router.push("/knowledge-bases")}
            className="text-gray-500 hover:text-gray-700"
          >
            ← 返回
          </button>
          <h1 className="text-xl font-bold">{kbName}</h1>
          <button
            onClick={() => router.push(`/chat?kb=${kbId}`)}
            className="ml-auto px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 text-sm"
          >
            开始对话
          </button>
        </div>
      </header>

      {/* Main */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Upload area */}
        <div
          className={`border-2 border-dashed rounded-lg p-8 text-center mb-6 transition-colors ${
            dragOver
              ? "border-blue-500 bg-blue-50"
              : "border-gray-300 bg-white"
          }`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            handleUpload(e.dataTransfer.files);
          }}
        >
          <div className="text-gray-500 mb-2">
            拖拽文件到此处上传，或
            <label className="text-blue-600 cursor-pointer hover:underline ml-1">
              点击选择文件
              <input
                type="file"
                className="hidden"
                multiple
                accept=".pdf,.docx"
                onChange={(e) => handleUpload(e.target.files)}
              />
            </label>
          </div>
          <div className="text-sm text-gray-400">
            支持 PDF、DOCX 格式，单文件最大 50MB
          </div>
          {uploading && (
            <div className="mt-2 text-blue-600">上传中...</div>
          )}
        </div>

        {/* Document list */}
        <h2 className="text-lg font-semibold mb-4">文档列表</h2>
        {docs.length === 0 ? (
          <div className="text-center text-gray-500 py-8">
            还没有文档，请上传文件
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow-md overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    文件名
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    类型
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    大小
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    状态
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    分块数
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    上传时间
                  </th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-700">
                    操作
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {docs.map((doc) => {
                  const status = STATUS_LABELS[doc.status] || STATUS_LABELS.pending;
                  return (
                    <tr key={doc.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3 text-sm">{doc.filename}</td>
                      <td className="px-4 py-3 text-sm text-gray-500">
                        {doc.file_type.toUpperCase()}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500">
                        {formatSize(doc.file_size)}
                      </td>
                      <td className={`px-4 py-3 text-sm ${status.color}`}>
                        {status.text}
                        {doc.error_message && (
                          <div className="text-xs text-red-400 mt-1">
                            {doc.error_message}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500">
                        {doc.chunk_count > 0 ? doc.chunk_count : "-"}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500">
                        {new Date(doc.created_at).toLocaleString("zh-CN")}
                      </td>
                      <td className="px-4 py-3 text-sm">
                        <button
                          onClick={() => handleDelete(doc.id)}
                          className="text-red-500 hover:text-red-700"
                        >
                          删除
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
