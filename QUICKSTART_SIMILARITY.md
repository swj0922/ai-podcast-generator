# 相似度检测功能快速开始

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install chromadb
# 或者
pip install -r requirements.txt
```

### 2. 运行测试（可选）

```bash
python test_similarity.py
```

### 3. 启动服务

```bash
cd backend/apps
python api.py
```

服务将在 `http://localhost:5000` 启动。

## 📊 使用流程

### 场景1：首次生成播客（无相似内容）

1. 发送生成请求
2. 系统生成脚本
3. 检测相似度 → 未发现相似内容
4. 自动存储到向量数据库
5. 生成音频
6. 返回结果

### 场景2：检测到相似内容

1. 发送生成请求
2. 系统生成脚本
3. 检测相似度 → **发现相似内容**
4. 显示警告信息（相似度、相似内容数量）
5. **等待用户确认**：
   - 选择"使用当前内容" → 存储并生成音频
   - 选择"重新生成" → 使用反重复提示词重新生成

## 🎯 关键特性

- ✅ 仅在相同类型中检测（jokes只与jokes比较）
- ✅ 相似度阈值：0.8（80%）
- ✅ 自动向量存储
- ✅ 智能避免重复

## 📁 文件说明

- `backend/db/vector_store_manager.py` - 向量数据库管理器
- `backend/agents/similarity_checker.py` - 相似度检测模块
- `相似度检测功能说明.md` - 详细功能文档
- `test_similarity.py` - 测试脚本

## ⚙️ 配置

### 调整相似度阈值

在 `backend/agents/similarity_checker.py`:
```python
similarity_threshold: float = 0.8  # 改为0.7或0.9
```

## ❓ 常见问题

**Q: 出现 "Collection does not exist" 错误怎么办？**
A: 运行以下命令测试和修复：
```bash
python test_chromadb.py
```

**Q: 如何清除测试数据？**
```python
from backend.db.vector_store_manager import vector_store_manager
vector_store_manager.clear_all()
```

**Q: 向量数据库存储在哪里？**
A: `data/chroma_db/` 目录

## 📚 相关文档

- `相似度检测功能说明.md` - 详细功能文档
- `故障排除.md` - 常见问题解决方案
- `test_chromadb.py` - ChromaDB连接测试脚本
- `test_similarity.py` - 相似度功能测试脚本
