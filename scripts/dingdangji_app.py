#!/usr/bin/env python3
"""叮当鸡配置助手：本地生成与检查 Mihomo 配置。"""
from __future__ import annotations
import os, shutil, sys, threading, logging, traceback
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
import yaml

RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(RESOURCE_ROOT / "scripts"))
import build_config

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DingDangJi"
SUBSCRIPTION_FILE = APP_DIR / "subscriptions.local.yaml"
OUTPUT_FILE = APP_DIR / "dist" / "config.yaml"
BACKUP_DIR = APP_DIR / "backups"
LOG_DIR = APP_DIR / "logs"
LOG_FILE = LOG_DIR / "dingdangji.log"

class DingDangJiApp:
    def __init__(self, root):
        self.root = root
        root.title("叮当鸡配置助手")
        root.geometry("820x760")
        root.minsize(700, 650)
        self.name_var = tk.StringVar(value="wenhong")
        self.url_var = tk.StringVar()
        self.show_url_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="准备就绪。订阅信息只保存在本机。")
        APP_DIR.mkdir(parents=True, exist_ok=True)
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=str(LOG_FILE), level=logging.INFO, encoding="utf-8", format="%(asctime)s [%(levelname)s] %(message)s")
        self._build_ui()
        self._load_local_subscription()

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 19, "bold"))
        style.configure("Action.TButton", font=("Microsoft YaHei UI", 10), padding=8)
        outer = ttk.Frame(self.root, padding=22)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="叮当鸡配置助手", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="本地更新订阅 · 生成 Mihomo 配置 · 检查与备份").pack(anchor="w", pady=(4, 18))

        sub = ttk.LabelFrame(outer, text="订阅设置（仅保存在这台电脑）", padding=14)
        sub.pack(fill="x")
        ttk.Label(sub, text="订阅名称").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(sub, textvariable=self.name_var, width=28).grid(row=0, column=1, sticky="ew", padx=(12, 0), pady=5)
        ttk.Label(sub, text="VLESS 订阅地址").grid(row=1, column=0, sticky="w", pady=5)
        self.url_entry = ttk.Entry(sub, textvariable=self.url_var, show="*")
        self.url_entry.grid(row=1, column=1, sticky="ew", padx=(12, 0), pady=5)
        ttk.Checkbutton(sub, text="显示地址", variable=self.show_url_var, command=self._toggle_url).grid(row=2, column=1, sticky="w", padx=(12, 0), pady=(3, 0))
        sub.columnconfigure(1, weight=1)
        ttk.Label(outer, text="支持 VLESS TCP / XHTTP 订阅（明文或 Base64）。请勿分享订阅地址、UUID 或密钥。", wraplength=650).pack(anchor="w", pady=(10, 16))

        actions = ttk.LabelFrame(outer, text="配置操作", padding=14)
        actions.pack(fill="x")
        self.save_btn = ttk.Button(actions, text="保存订阅", style="Action.TButton", command=self.save_subscription)
        self.save_btn.grid(row=0, column=0, sticky="ew", padx=4, pady=5)
        self.build_btn = ttk.Button(actions, text="更新并生成配置", style="Action.TButton", command=self.start_build)
        self.build_btn.grid(row=0, column=1, sticky="ew", padx=4, pady=5)
        self.check_btn = ttk.Button(actions, text="检查已生成配置", style="Action.TButton", command=self.check_config)
        self.check_btn.grid(row=1, column=0, sticky="ew", padx=4, pady=5)
        self.open_btn = ttk.Button(actions, text="打开配置文件夹", style="Action.TButton", command=self.open_output_folder)
        self.open_btn.grid(row=1, column=1, sticky="ew", padx=4, pady=5)
        self.test_btn = ttk.Button(actions, text="仅测试订阅", style="Action.TButton", command=self.start_test)
        self.test_btn.grid(row=2, column=0, sticky="ew", padx=4, pady=5)
        self.restore_btn = ttk.Button(actions, text="恢复上一份备份", style="Action.TButton", command=self.restore_backup)
        self.restore_btn.grid(row=2, column=1, sticky="ew", padx=4, pady=5)
        self.progress = ttk.Progressbar(actions, mode="indeterminate")
        self.progress.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=(8, 2))
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)

        info = ttk.LabelFrame(outer, text="安全说明", padding=12)
        info.pack(fill="x", pady=(16, 0))
        ttk.Label(info, text=(
            "• 订阅地址保存在本机的 LocalAppData/DingDangJi，不会上传 GitHub。\n"
            "• 新配置生成在本机 dist 文件夹；更新时最多保留 7 份旧配置备份。\n"
            "• 本软件不会自动修改 Clash Verge Rev 当前配置，请先在客户端单独验证。"
        ), justify="left", wraplength=650).pack(anchor="w")
        diag = ttk.LabelFrame(outer, text="运行日志与诊断", padding=10)
        diag.pack(fill="both", expand=True, pady=(14, 0))
        self.log_text = tk.Text(diag, height=7, wrap="word", state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)
        log_actions = ttk.Frame(diag)
        log_actions.pack(fill="x", pady=(7, 0))
        ttk.Button(log_actions, text="复制诊断信息", command=self.copy_diagnostics).pack(side="left", padx=(0, 6))
        ttk.Button(log_actions, text="打开日志文件", command=self.open_log_file).pack(side="left", padx=6)
        ttk.Button(log_actions, text="清空界面日志", command=self.clear_log_view).pack(side="left", padx=6)
        ttk.Separator(outer).pack(fill="x", pady=(10, 8))
        ttk.Label(outer, textvariable=self.status_var, wraplength=650).pack(anchor="w")
        self.log("程序启动。订阅内容和密钥不会写入日志。")

    def log(self, message, level="info"):
        logging.info(message) if level == "info" else logging.error(message)
        if hasattr(self, "log_text"):
            self.log_text.configure(state="normal")
            self.log_text.insert("end", f"{datetime.now():%H:%M:%S}  {message}\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

    def copy_diagnostics(self):
        try:
            content = LOG_FILE.read_text(encoding="utf-8") if LOG_FILE.exists() else "暂无日志"
            self.root.clipboard_clear()
            self.root.clipboard_append(content[-12000:])
            messagebox.showinfo("已复制", "诊断日志已复制。分享前请再次检查，不要包含订阅地址或个人信息。")
        except OSError as exc:
            messagebox.showerror("复制失败", str(exc))

    def open_log_file(self):
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        if not LOG_FILE.exists():
            LOG_FILE.write_text("叮当鸡诊断日志\\n", encoding="utf-8")
        os.startfile(LOG_FILE)

    def clear_log_view(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.log("界面日志已清空；历史日志文件未删除。")

    def _toggle_url(self):
        self.url_entry.configure(show="" if self.show_url_var.get() else "*")

    def _load_local_subscription(self):
        try:
            if SUBSCRIPTION_FILE.exists():
                data = yaml.safe_load(SUBSCRIPTION_FILE.read_text(encoding="utf-8")) or {}
                items = data.get("subscriptions", [])
                if items:
                    self.name_var.set(items[0].get("name", "wenhong"))
                    self.url_var.set(items[0].get("url", ""))
        except Exception:
            self.status_var.set("本地订阅文件无法读取。请重新填写并保存。")

    def save_subscription(self, show_message=True):
        name, url = self.name_var.get().strip(), self.url_var.get().strip()
        if not name or not url:
            if show_message:
                messagebox.showwarning("信息不完整", "请填写订阅名称和订阅地址。")
            return False
        data = {"subscriptions": [{"name": name, "format": "v2ray", "url": url}]}
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            temp = SUBSCRIPTION_FILE.with_suffix(".tmp")
            temp.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
            temp.replace(SUBSCRIPTION_FILE)
        except OSError:
            if show_message:
                messagebox.showerror("保存失败", "无法在本机保存订阅设置。")
            return False
        self.status_var.set("订阅设置已保存在本机。")
        self.log("订阅设置已保存到本机（地址已隐藏）。")
        if show_message:
            messagebox.showinfo("保存成功", "订阅信息已保存在本机，不会上传 GitHub。")
        return True

    def start_test(self):
        if not self.save_subscription(show_message=False):
            messagebox.showwarning("信息不完整", "请填写订阅名称和订阅地址。")
            return
        self._set_busy(True)
        self.status_var.set("正在测试订阅连接与格式……")
        self.log("开始仅测试订阅：读取服务器响应并检查节点格式，不生成配置。")
        threading.Thread(target=self._test_worker, daemon=True).start()

    def _test_worker(self):
        try:
            providers, nodes = build_config.read_sources(SUBSCRIPTION_FILE, allow_example=False)
            result = f"订阅测试通过：识别到 {len(nodes)} 个 VLESS 节点、{len(providers)} 个 provider。"
            self.root.after(0, lambda message=result: self._test_done(message, True))
        except Exception as exc:
            msg = str(exc)
            logging.exception("订阅测试失败：%s", msg)
            self.root.after(0, lambda message=msg: self._test_done("订阅测试失败：" + message, False))

    def _test_done(self, message, success):
        self._set_busy(False)
        self.status_var.set(message)
        self.log(message, "info" if success else "error")
        if success:
            messagebox.showinfo("订阅测试通过", message + "\\n\\n尚未生成配置，也未修改 Clash Verge Rev。")
        else:
            messagebox.showerror("订阅测试失败", message + "\\n\\n请查看下方运行日志。")

    def start_build(self):
        # Always persist the current form values before fetching, so edits are not ignored.
        if not self.save_subscription(show_message=False):
            messagebox.showwarning("信息不完整", "请填写订阅名称和订阅地址。")
            return
        self._set_busy(True)
        self.status_var.set("正在读取订阅并生成配置，请稍候……")
        self.log("开始更新订阅并生成配置。")
        threading.Thread(target=self._build_worker, daemon=True).start()

    def _build_worker(self):
        try:
            providers, nodes = build_config.read_sources(SUBSCRIPTION_FILE, allow_example=False)
            if not providers and not nodes:
                raise ValueError("订阅中没有可用节点或 provider。")
            template = build_config.load_yaml(RESOURCE_ROOT / "config-template.yaml")
            routing = build_config.load_yaml(RESOURCE_ROOT / "routing.yaml")
            config = build_config.validate_and_build(template, routing, providers, nodes)
            rendered = yaml.safe_dump(config, allow_unicode=True, sort_keys=False, width=100)
            checked = yaml.safe_load(rendered)
            if not isinstance(checked, dict) or not checked.get("proxy-groups") or not checked.get("rules"):
                raise ValueError("生成后的配置结构检查未通过。")
            OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            if OUTPUT_FILE.exists():
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                shutil.copy2(OUTPUT_FILE, BACKUP_DIR / f"config-{stamp}.yaml")
            temp = OUTPUT_FILE.with_suffix(".next")
            temp.write_text(rendered, encoding="utf-8")
            temp.replace(OUTPUT_FILE)
            backups = sorted(BACKUP_DIR.glob("config-*.yaml"), key=lambda p: p.stat().st_mtime, reverse=True)
            for old in backups[7:]:
                old.unlink(missing_ok=True)
            summary = f"生成成功：{len(nodes)} 个 VLESS 节点，{len(providers)} 个 provider。已完成 YAML 结构检查。"
            logging.info(summary)
            self.root.after(0, lambda: self._build_done(summary, True))
        except Exception as exc:
            msg = str(exc)
            logging.exception("订阅更新或配置生成失败：%s", msg)
            self.root.after(0, lambda message=msg: self._build_done("生成失败：" + message, False))

    def _build_done(self, message, success):
        self._set_busy(False)
        self.status_var.set(message)
        self.log(message, "info" if success else "error")
        if success:
            messagebox.showinfo("配置已生成", message + "\n\n文件位置：\n" + str(OUTPUT_FILE) +
                "\n\n这是静态 YAML 检查，不代表节点已连通。当前客户端配置没有被修改。")
        else:
            messagebox.showerror("生成未完成", message)

    def _set_busy(self, busy):
        state = "disabled" if busy else "normal"
        for button in (self.save_btn, self.build_btn, self.test_btn, self.check_btn, self.open_btn, self.restore_btn):
            button.configure(state=state)
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def check_config(self):
        if not OUTPUT_FILE.exists():
            messagebox.showwarning("尚无配置", "请先点击“更新并生成配置”。")
            return
        try:
            data = yaml.safe_load(OUTPUT_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("YAML 顶层不是对象。")
            groups, rules = data.get("proxy-groups"), data.get("rules")
            if not isinstance(groups, list) or not groups:
                raise ValueError("缺少 proxy-groups。")
            if not isinstance(rules, list) or not rules:
                raise ValueError("缺少 rules。")
            messagebox.showinfo("静态检查通过",
                f"YAML 格式正确。\n策略组：{len(groups)} 个\n分流规则：{len(rules)} 条\n"
                f"VLESS 节点：{len(data.get('proxies', []))} 个\n"
                f"Provider：{len(data.get('proxy-providers', {}))} 个\n\n"
                "注意：这不是 Mihomo 内核校验，也不代表节点网络连通。")
            self.status_var.set("配置静态检查通过；尚未验证内核兼容性和节点连通性。")
            self.log("静态 YAML 检查通过。")
        except Exception as exc:
            self.log("配置检查失败：" + str(exc), "error")
            messagebox.showerror("检查未通过", "配置检查失败：" + str(exc))

    def open_output_folder(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        os.startfile(OUTPUT_FILE.parent)

    def restore_backup(self):
        backups = sorted(BACKUP_DIR.glob("config-*.yaml"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not backups:
            messagebox.showinfo("没有备份", "目前还没有可恢复的配置备份。")
            return
        latest = backups[0]
        if not messagebox.askyesno("确认恢复",
            f"将最近一份备份恢复到：\n{OUTPUT_FILE}\n\n{latest.name}\n\n不会修改 Clash Verge Rev 当前配置。继续吗？"):
            return
        try:
            OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(latest, OUTPUT_FILE)
            self.status_var.set("已恢复最近一份本地配置备份。")
            messagebox.showinfo("恢复成功", "备份已恢复到本地生成目录，未修改客户端配置。")
        except OSError:
            messagebox.showerror("恢复失败", "无法恢复备份文件。")

def main():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    DingDangJiApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
