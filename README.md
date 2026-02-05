# FreeAskWorld VLN-Zero Adapter

[English](#english) | [中文](#chinese)

---

<a name="english"></a>
## 🇬🇧 English Description

### Overview
This project serves as a **ROS 2 Adapter** for the FreeAskWorld Simulator. It implements a **Vision-Language Navigation (VLN)** agent driven by GPT-4o, bridging the gap between high-level reasoning and low-level simulator control.

### Key Features
* **ROS 2 Architecture:** Fully compliant `ament_python` package structure.
* **Adapter Pattern:** Translates discrete agent action IDs (e.g., `1`, `2`) into simulator-compatible string commands (`SimulatorCommand`).
* **Custom Message Integration:** Uses `SimulatorCommand.msg` for cross-language communication between Unity (C#) and ROS 2 (Python).

### 📂 Directory Structure
* **`simulator_messages`**: Contains custom ROS 2 message definitions (Includes the critical `SimulatorCommand.msg`).
* **`vln_zero_adapter`**: The main logic node containing the GPT-4o agent and ROS 2 communication bridge.

### 🚀 Installation & Usage

#### 1. Build the Workspace
Since this package contains custom message definitions, it must be compiled first.

```bash
cd freeaskworld_vln_zero
colcon build
```

#### 2. Source the Environment
Load the compiled messages and nodes into your current shell.

```bash
source install/setup.bash
```

#### 3. Run the Agent (Brain)
Make sure your OpenAI API Key is set, then start the node:

```bash
export OPENAI_API_KEY="sk-..."
ros2 run vln_zero_adapter brain
```

> **⚠️ Important Note:**
> This project depends on a modified version of `simulator_messages` (specifically the `SimulatorCommand.msg`). Please ensure you use the version provided in this repository to avoid `ImportError`.

---

<a name="chinese"></a>
## 🇨🇳 中文说明 (Chinese)

### 项目简介
本项目是 FreeAskWorld 仿真器的 **ROS 2 适配器**。它实现了一个基于 GPT-4o 的**视觉语言导航 (VLN)** 智能体，打通了上层大模型推理与底层仿真器控制之间的通信壁垒。

### 核心功能
* **ROS 2 架构：** 采用标准的 `ament_python` 包结构，易于集成和部署。
* **适配器模式 (Adapter)：** 负责将智能体输出的离散动作 ID（如 `1`, `2`）“翻译”为仿真器可执行的字符串指令（`SimulatorCommand`）。
* **自定义消息：** 使用 `SimulatorCommand.msg` 实现 Unity (C#) 与 ROS 2 (Python) 之间的跨语言通信。

### 📂 目录结构
* **`simulator_messages`**: 包含自定义的 ROS 2 消息定义（内含关键的 `SimulatorCommand.msg` 文件）。
* **`vln_zero_adapter`**: 核心逻辑节点，包含 GPT-4o Agent 逻辑与 ROS 2 通信桥接代码。

### 🚀 安装与运行

#### 1. 编译工作空间
由于包含自定义消息定义，首次运行前必须进行编译。

```bash
cd freeaskworld_vln_zero
colcon build
```

#### 2. 加载环境
将编译好的消息和节点加载到当前终端环境中。

```bash
source install/setup.bash
```

#### 3. 启动智能体 (Brain)
请确保已设置 OpenAI API Key，然后启动节点：

```bash
export OPENAI_API_KEY="sk-..."
ros2 run vln_zero_adapter brain
```

> **⚠️ 重要提示：**
> 本项目依赖经过修改的 `simulator_messages` 包（特别是新增的 `SimulatorCommand.msg`）。请务必使用本仓库中提供的版本进行覆盖更新，否则可能会因找不到消息定义而报错。

