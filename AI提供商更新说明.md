# AI提供商更新说明

## 更新日期：2025-11-23

## 主要更改

为了与后端 `model_manager.py` 中定义的AI提供商保持一致，我们对系统设置中的AI配置进行了更新。

## 支持的AI提供商

系统现在支持以下三个AI提供商：

### 1. Gemini（Google）

**提供商标识**: `gemini`

**可用模型**：
- `gemini-2.5-flash` - 快速响应版本（推荐）
  - 优点：响应速度快，成本低
  - 适用场景：日常对话、快速内容生成
  
- `gemini-2.5-pro` - 高质量版本
  - 优点：输出质量高，推理能力强
  - 适用场景：复杂任务、专业内容生成

**API密钥获取**：
- 访问 https://aistudio.google.com/ 或 https://makersuite.google.com/app/apikey
- 注册并创建API密钥

**环境变量配置**：
```bash
GEMINI_API_KEY=your-gemini-api-key
```

---

### 2. Qwen（通义千问 - 阿里）

**提供商标识**: `qwen`

**可用模型**：
- `qwen3-max` - 最强性能版本
  - 优点：最强的推理和理解能力
  - 适用场景：复杂推理、专业领域
  
- `qwen3-max-preview` - 预览版本
  - 优点：体验最新功能
  - 适用场景：测试新特性
  
- `qwen-plus` - 增强版本
  - 优点：性能与成本平衡
  - 适用场景：一般性任务
  
- `qwen-flash` - 快速版本
  - 优点：响应速度最快
  - 适用场景：实时对话、快速响应

**API密钥获取**：
- 访问 https://dashscope.aliyun.com/
- 注册阿里云账号并开通DashScope服务
- 创建API密钥（即DASHSCOPE_API_KEY）

**环境变量配置**：
```bash
DASHSCOPE_API_KEY=your-dashscope-api-key
```

---

### 3. Doubao（豆包 - 字节跳动）

**提供商标识**: `doubao`

**可用模型**：
- `Doubao-Seed-1.6` - 标准版本
  - 优点：稳定可靠
  - 适用场景：通用任务
  
- `Doubao-Seed-1.6-thinking` - 思考版本
  - 优点：增强推理能力
  - 适用场景：复杂问题解决
  
- `Doubao-seed-1.6-flash` - 快速版本
  - 优点：响应速度快
  - 适用场景：实时交互

**API密钥获取**：
- 访问 https://console.volcengine.com/ark
- 注册火山引擎账号
- 创建豆包API密钥

**环境变量配置**：
```bash
DOUBAO_API_KEY=your-doubao-api-key
```

---

## 配置方式

### 方式一：通过系统设置界面（推荐）

1. 启动系统后，进入 **"系统设置"** -> **"AI设置"**
2. 从下拉菜单中选择AI提供商：
   - Gemini
   - Qwen
   - Doubao
3. 根据选择的提供商，模型列表会自动更新
4. 选择合适的模型
5. 输入对应的API密钥
6. 调整其他参数（temperature、max_tokens等）
7. 点击 **"测试连接"** 验证配置
8. 点击 **"保存设置"**

### 方式二：手动编辑配置文件

编辑 `configs/settings.json`：

```json
{
  "ai": {
    "provider": "qwen",
    "model": "qwen3-max",
    "api_key": "your-api-key-here",
    "temperature": 0.7,
    "max_tokens": 1000,
    "base_url": ""
  }
}
```

### 方式三：配置环境变量

编辑 `.env` 文件：

```bash
# Gemini
GEMINI_API_KEY=your-gemini-key

# Qwen
DASHSCOPE_API_KEY=your-dashscope-key

# Doubao
DOUBAO_API_KEY=your-doubao-key

# 模型名称
MODEL_NAME=qwen3-max
```

---

## 模型选择建议

### 速度优先
- Gemini: `gemini-2.5-flash`
- Qwen: `qwen-flash`
- Doubao: `Doubao-seed-1.6-flash`

### 质量优先
- Gemini: `gemini-2.5-pro`
- Qwen: `qwen3-max`
- Doubao: `Doubao-Seed-1.6-thinking`

### 成本优先
- Gemini: `gemini-2.5-flash`（推荐）
- Qwen: `qwen-flash`
- Doubao: `Doubao-seed-1.6-flash`

---

## 功能特性

### 动态模型列表
前端会根据选择的AI提供商自动更新可用的模型列表，无需手动查找支持的模型。

### 智能提示
- 未选择提供商时，模型列表会提示 "请先选择AI提供商"
- 切换提供商时，会自动清空之前选择的模型
- 确保用户始终选择正确的提供商-模型组合

### 配置验证
- 提供 "测试连接" 功能，验证API密钥是否有效
- 保存前检查必填项
- 实时错误提示

---

## 兼容性说明

### 后端兼容性
- ✅ 完全兼容 `backend/db/model_manager.py` 中定义的三个提供商
- ✅ 模型识别逻辑与后端一致
- ✅ API密钥管理统一

### 配置迁移
如果您之前使用了其他提供商（如OpenAI、Azure等），需要：
1. 重新选择支持的提供商之一
2. 配置对应的API密钥
3. 选择合适的模型

---

## 注意事项

1. **API密钥安全**
   - 请妥善保管您的API密钥
   - 不要将API密钥提交到版本控制系统
   - 定期更换API密钥

2. **配额管理**
   - 注意监控各提供商的API使用配额
   - 合理选择模型以控制成本
   - 建议在系统设置中查看Token使用情况

3. **网络要求**
   - Gemini: 需要能访问Google服务
   - Qwen: 阿里云服务，国内访问良好
   - Doubao: 火山引擎服务，国内访问良好

4. **首次配置**
   - 建议先使用 "测试连接" 功能验证配置
   - 确认连接成功后再进行实际使用
   - 如遇问题，查看终端日志获取详细错误信息

---

## 故障排除

### 问题1: 选择提供商后看不到模型列表
**解决方案**: 刷新页面或重新选择提供商

### 问题2: API连接测试失败
**可能原因**:
- API密钥错误或过期
- 网络连接问题
- API配额不足

**解决方案**:
- 检查API密钥是否正确
- 确认网络连接正常
- 登录对应平台检查配额

### 问题3: 模型调用失败
**可能原因**:
- 模型名称错误
- API密钥权限不足
- 模型不可用

**解决方案**:
- 确认选择的模型在提供商支持列表中
- 检查API密钥是否有对应模型的访问权限
- 查看提供商官网确认模型可用性

---

## 更新的文件

### 后端
- `backend/core/settings_manager.py` - 更新默认配置

### 前端
- `frontend/src/pages/Settings.js` - 更新AI设置界面

### 配置
- `configs/settings.example.json` - 更新配置示例
- `configs/README.md` - 更新配置说明

### 文档
- `快速启动指南.md` - 更新AI配置说明
- `AI提供商更新说明.md` - 本文档（新增）

---

## 反馈与支持

如有任何问题或建议，欢迎反馈！

