# -*- coding: utf-8 -*-
"""指定 IP 切换器 - 单文件 GUI 版"""
import os
import sys
import re
import json
import ctypes
import ipaddress
import subprocess
import traceback
import time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton, QComboBox, QLabel,
    QProgressBar, QMessageBox, QDialog, QFormLayout, QLineEdit,
    QHeaderView, QAbstractItemView,
)

FROZEN = getattr(sys, "frozen", False)
APP_DIR = Path(os.path.dirname(sys.executable if FROZEN else os.path.abspath(__file__)))

# ---------------------------------------------------------------- 多语言
LANGS = ["zh-CN", "zh-TW", "en", "ja", "ko", "es", "fr", "de", "ru", "pt"]
LANG_LABELS = ["简体中文", "繁體中文", "English", "日本語", "한국어",
               "Español", "Français", "Deutsch", "Русский", "Português"]

_T = {
 "title": ["指定 IP 切换器", "指定 IP 切換器", "IP Profile Switcher", "IP プロファイル切替",
           "IP 프로필 전환", "Cambiador de perfiles IP", "Gestionnaire de profils IP",
           "IP-Profilwechsler", "Переключатель IP-профилей", "Alternador de perfis IP"],
 "lang": ["语言：", "語言：", "Language:", "言語：", "언어:", "Idioma:", "Langue :",
          "Sprache:", "Язык:", "Idioma:"],
 "col_name": ["名称", "名稱", "Name", "名前", "이름", "Nombre", "Nom", "Name", "Имя", "Nome"],
 "col_ip": ["IP 地址", "IP 位址", "IP address", "IP アドレス", "IP 주소",
            "Dirección IP", "Adresse IP", "IP-Adresse", "IP-адрес", "Endereço IP"],
 "col_gw": ["默认网关", "預設閘道", "Default gateway", "デフォルト ゲートウェイ",
            "기본 게이트웨이", "Puerta de enlace", "Passerelle", "Standardgateway",
            "Основной шлюз", "Gateway padrão"],
 "col_nic": ["网卡", "網路介面卡", "Adapter", "アダプター", "어댑터",
             "Adaptador", "Carte réseau", "Netzwerkadapter", "Сетевой адаптер", "Adaptador"],
 "col_state": ["状态", "狀態", "Status", "状態", "상태", "Estado", "État", "Status",
               "Статус", "Estado"],
 "state_up": ["已连接", "已連線", "Connected", "接続済み", "연결됨", "Conectado",
              "Connecté", "Verbunden", "Подключено", "Conectado"],
 "state_down": ["未连接", "未連線", "Disconnected", "未接続", "연결 안 됨", "Desconectado",
                "Déconnecté", "Getrennt", "Не подключено", "Desconectado"],
 "state_unknown": ["未知", "未知", "Unknown", "不明", "알 수 없음", "Desconocido",
                   "Inconnu", "Unbekannt", "Неизвестно", "Desconhecido"],
 "btn_repair": ["恢复网络", "復原網路", "Repair network", "ネットワークを修復",
                "네트워크 복구", "Reparar red", "Réparer le réseau",
                "Netzwerk reparieren", "Восстановить сеть", "Reparar rede"],
 "rep_step1": ["恢复为自动获取 IP", "復原為自動取得 IP", "Restoring DHCP for IP",
               "IP を自動取得に戻す", "IP 자동 획득으로 복원", "Restaurando IP por DHCP",
               "Restauration IP DHCP", "IP auf DHCP zurücksetzen",
               "Восстановление DHCP для IP", "A restaurar IP por DHCP"],
 "rep_step2": ["恢复为自动获取 DNS", "復原為自動取得 DNS", "Restoring DHCP for DNS",
               "DNS を自動取得に戻す", "DNS 자동 획득으로 복원", "Restaurando DNS por DHCP",
               "Restauration DNS DHCP", "DNS auf DHCP zurücksetzen",
               "Восстановление DHCP для DNS", "A restaurar DNS por DHCP"],
 "rep_step3": ["重新获取地址并校验路由", "重新取得位址並檢查路由", "Renewing lease and checking routes",
               "アドレスを再取得し経路を確認", "주소 갱신 및 경로 확인", "Renovando y verificando rutas",
               "Renouvellement et vérification des routes", "Adresse erneuern und Routen prüfen",
               "Обновление адреса и проверка маршрутов", "A renovar e verificar rotas"],
 "btn_add": ["新增", "新增", "Add", "追加", "추가", "Añadir", "Ajouter", "Hinzufügen", "Добавить", "Adicionar"],
 "btn_edit": ["修改", "修改", "Edit", "編集", "편집", "Editar", "Modifier", "Bearbeiten", "Изменить", "Editar"],
 "btn_del": ["删除", "刪除", "Delete", "削除", "삭제", "Eliminar", "Supprimer", "Löschen", "Удалить", "Excluir"],
 "btn_switch": ["切换到此配置", "切換到此設定", "Switch to this profile", "このプロファイルに切り替える",
                "이 프로필로 전환", "Cambiar a este perfil", "Basculer vers ce profil",
                "Zu diesem Profil wechseln", "Переключиться на этот профиль", "Alternar para este perfil"],
 "hint": ["双击某一行可直接切换；切换会短暂断开当前网络。", "按兩下某一列可直接切換；切換會短暫中斷目前網路。",
          "Double-click a row to switch. The network drops briefly during switching.",
          "行をダブルクリックすると切り替えます。切り替え中は一時的にネットワークが切断されます。",
          "행을 더블클릭하면 전환합니다. 전환 중 네트워크가 잠시 끊깁니다.",
          "Haga doble clic en una fila para cambiar. La red se interrumpe brevemente.",
          "Double-cliquez une ligne pour basculer. Le réseau est brièvement interrompu.",
          "Doppelklick auf eine Zeile wechselt. Das Netzwerk wird kurz unterbrochen.",
          "Двойной щелчок по строке переключает профиль. Сеть кратковременно прерывается.",
          "Clique duas vezes numa linha para alternar. A rede é interrompida por instantes."],
 "status_ready": ["就绪", "就緒", "Ready", "準備完了", "준비", "Listo", "Prêt", "Bereit", "Готов", "Pronto"],
 "status_switching": ["正在切换...", "正在切換...", "Switching...", "切り替え中...", "전환 중...",
                      "Cambiando...", "Basculement...", "Wechsel läuft...", "Переключение...", "Alternando..."],
 "status_ok": ["已切换到 {ip}", "已切換到 {ip}", "Switched to {ip}", "{ip} に切り替えました",
               "{ip}(으)로 전환했습니다", "Cambiado a {ip}", "Basculé vers {ip}",
               "Gewechselt zu {ip}", "Переключено на {ip}", "Alternado para {ip}"],
 "status_fail": ["切换失败", "切換失敗", "Switch failed", "切り替えに失敗しました", "전환 실패",
                 "Error al cambiar", "Échec du basculement", "Wechsel fehlgeschlagen",
                 "Переключение не удалось", "Falha na alternância"],
 "confirm_title": ["确认切换", "確認切換", "Confirm switch", "切り替えの確認", "전환 확인",
                   "Confirmar cambio", "Confirmer le basculement", "Wechsel bestätigen",
                   "Подтвердить переключение", "Confirmar alternância"],
 "confirm_msg": ["确定要切换到以下配置吗？\n\n名称：{name}\nIP：{ip}\n网关：{gw}\n网卡：{nic}\n\n切换会短暂断开当前网络。",
                 "確定要切換到以下設定嗎？\n\n名稱：{name}\nIP：{ip}\n閘道：{gw}\n網卡：{nic}\n\n切換會短暫中斷目前網路。",
                 "Switch to this profile?\n\nName: {name}\nIP: {ip}\nGateway: {gw}\nAdapter: {nic}\n\nThe network will drop briefly.",
                 "このプロファイルに切り替えますか？\n\n名前：{name}\nIP：{ip}\nゲートウェイ：{gw}\nアダプター：{nic}\n\n切り替え中は一時的に切断されます。",
                 "이 프로필로 전환할까요?\n\n이름: {name}\nIP: {ip}\n게이트웨이: {gw}\n어댑터: {nic}\n\n전환 중 네트워크가 잠시 끊깁니다.",
                 "¿Cambiar a este perfil?\n\nNombre: {name}\nIP: {ip}\nPuerta de enlace: {gw}\nAdaptador: {nic}\n\nLa red se interrumpe brevemente.",
                 "Basculer vers ce profil ?\n\nNom : {name}\nIP : {ip}\nPasserelle : {gw}\nCarte : {nic}\n\nLe réseau sera brièvement interrompu.",
                 "Zu diesem Profil wechseln?\n\nName: {name}\nIP: {ip}\nGateway: {gw}\nAdapter: {nic}\n\nDas Netzwerk wird kurz unterbrochen.",
                 "Переключиться на этот профиль?\n\nИмя: {name}\nIP: {ip}\nШлюз: {gw}\nАдаптер: {nic}\n\nСеть кратковременно прервётся.",
                 "Alternar para este perfil?\n\nNome: {name}\nIP: {ip}\nGateway: {gw}\nAdaptador: {nic}\n\nA rede será interrompida por instantes."],
 "del_title": ["确认删除", "確認刪除", "Confirm delete", "削除の確認", "삭제 확인",
               "Confirmar eliminación", "Confirmer la suppression", "Löschen bestätigen",
               "Подтвердить удаление", "Confirmar exclusão"],
 "del_msg": ["确定删除配置「{name}」吗？", "確定刪除設定「{name}」嗎？", "Delete profile \"{name}\"?",
             "プロファイル「{name}」を削除しますか？", "'{name}' 프로필을 삭제할까요?",
             "¿Eliminar el perfil «{name}»?", "Supprimer le profil « {name} » ?",
             "Profil „{name}“ löschen?", "Удалить профиль «{name}»?", "Excluir o perfil «{name}»?"],
 "step1": ["备份当前配置", "備份目前設定", "Backing up current config", "現在の設定をバックアップ",
           "현재 구성 백업", "Respaldando configuración", "Sauvegarde de la configuration",
           "Konfiguration sichern", "Резервное копирование настроек", "A copiar a configuração"],
 "step2": ["检查网卡与现有路由", "檢查網卡與現有路由", "Checking adapter and routes",
           "アダプターと経路を確認", "어댑터 및 경로 확인", "Verificando adaptador y rutas",
           "Vérification de la carte et des routes", "Adapter und Routen prüfen",
           "Проверка адаптера и маршрутов", "A verificar adaptador e rotas"],
 "step3": ["应用 IP 与网关", "套用 IP 與閘道", "Applying IP and gateway", "IP とゲートウェイを適用",
           "IP 및 게이트웨이 적용", "Aplicando IP y puerta de enlace", "Application de l'IP et de la passerelle",
           "IP und Gateway anwenden", "Применение IP и шлюза", "A aplicar IP e gateway"],
 "step4": ["应用 DNS 并刷新缓存", "套用 DNS 並快取更新", "Applying DNS and flushing cache",
           "DNS を適用してキャッシュを更新", "DNS 적용 및 캐시 갱신", "Aplicando DNS y vaciando caché",
           "Application du DNS et vidage du cache", "DNS anwenden und Cache leeren",
           "Применение DNS и сброс кэша", "A aplicar DNS e limpar cache"],
 "step5": ["验证生效配置", "驗證生效設定", "Verifying active config", "有効な設定を確認",
           "적용된 구성 확인", "Verificando configuración", "Vérification de la configuration",
           "Konfiguration prüfen", "Проверка настроек", "A verificar a configuração"],
 "done_title": ["切换完成", "切換完成", "Switch complete", "切り替え完了", "전환 완료",
                "Cambio completado", "Basculement terminé", "Wechsel abgeschlossen",
                "Переключение выполнено", "Alternância concluída"],
 "done_msg": ["已切换到 {ip}\n网关：{gw}\n\n当前生效配置：\n{detail}",
              "已切換到 {ip}\n閘道：{gw}\n\n目前生效設定：\n{detail}",
              "Switched to {ip}\nGateway: {gw}\n\nActive configuration:\n{detail}",
              "{ip} に切り替えました\nゲートウェイ：{gw}\n\n現在の設定：\n{detail}",
              "{ip}(으)로 전환했습니다\n게이트웨이: {gw}\n\n현재 구성:\n{detail}",
              "Cambiado a {ip}\nPuerta de enlace: {gw}\n\nConfiguración activa:\n{detail}",
              "Basculé vers {ip}\nPasserelle : {gw}\n\nConfiguration active :\n{detail}",
              "Gewechselt zu {ip}\nGateway: {gw}\n\nAktive Konfiguration:\n{detail}",
              "Переключено на {ip}\nШлюз: {gw}\n\nАктивная конфигурация:\n{detail}",
              "Alternado para {ip}\nGateway: {gw}\n\nConfiguração ativa:\n{detail}"],
 "fail_title": ["切换失败", "切換失敗", "Switch failed", "切り替えに失敗", "전환 실패",
                "Error al cambiar", "Échec du basculement", "Wechsel fehlgeschlagen",
                "Переключение не удалось", "Falha na alternância"],
 "fail_msg": ["在「{step}」步骤出错：\n{error}\n\n切换前配置已保存到：\n{backup}\n\n其他网卡未做改动；若无法上网，请点「恢复网络」。",
              "在「{step}」步驟發生錯誤：\n{error}\n\n切換前設定已儲存到：\n{backup}\n\n其他網卡未更動；若無法上網，請按「復原網路」。",
              "Failed at \"{step}\":\n{error}\n\nPre-switch config saved to:\n{backup}\n\nOther adapters were left untouched. If offline, click \"Repair network\".",
              "「{step}」でエラー：\n{error}\n\n切替前の設定を保存しました：\n{backup}\n\n他のアダプターは変更していません。オフラインの場合は「ネットワークを修復」を押してください。",
              "'{step}' 단계에서 오류:\n{error}\n\n전환 전 구성 저장 위치:\n{backup}\n\n다른 어댑터는 변경되지 않았습니다. 오프라인이면 '네트워크 복구'를 누르세요.",
              "Error en «{step}»:\n{error}\n\nConfiguración previa guardada en:\n{backup}\n\nLas demás tarjetas no se modificaron. Si no hay red, pulse «Reparar red».",
              "Échec à « {step} » :\n{error}\n\nConfiguration précédente enregistrée dans :\n{backup}\n\nLes autres cartes n'ont pas été modifiées. Si hors ligne, cliquez sur « Réparer le réseau ».",
              "Fehler bei „{step}“:\n{error}\n\nVorherige Konfiguration gespeichert unter:\n{backup}\n\nAndere Adapter wurden nicht geändert. Bei Netzproblemen „Netzwerk reparieren“ klicken.",
              "Ошибка на шаге «{step}»:\n{error}\n\nКонфигурация до переключения сохранена:\n{backup}\n\nДругие адаптеры не изменены. Если сети нет, нажмите «Восстановить сеть».",
              "Falha em «{step}»:\n{error}\n\nConfiguração anterior guardada em:\n{backup}\n\nAs outras placas não foram alteradas. Se estiver offline, clique em «Reparar rede»."],
 "dlg_add": ["新增配置", "新增設定", "Add profile", "プロファイルを追加", "프로필 추가",
             "Añadir perfil", "Ajouter un profil", "Profil hinzufügen", "Добавить профиль", "Adicionar perfil"],
 "dlg_edit": ["修改配置", "修改設定", "Edit profile", "プロファイルを編集", "프로필 편집",
              "Editar perfil", "Modifier le profil", "Profil bearbeiten", "Изменить профиль", "Editar perfil"],
 "f_name": ["名称", "名稱", "Name", "名前", "이름", "Nombre", "Nom", "Name", "Имя", "Nome"],
 "f_type": ["类型", "類型", "Type", "種類", "유형", "Tipo", "Type", "Typ", "Тип", "Tipo"],
 "f_nic": ["网卡名称", "網卡名稱", "Adapter name", "アダプター名", "어댑터 이름",
           "Nombre del adaptador", "Nom de la carte", "Adaptername", "Имя адаптера", "Nome do adaptador"],
 "f_ip": ["IP 地址", "IP 位址", "IP address", "IP アドレス", "IP 주소",
          "Dirección IP", "Adresse IP", "IP-Adresse", "IP-адрес", "Endereço IP"],
 "f_mask": ["子网掩码", "子網路遮罩", "Subnet mask", "サブネット マスク", "서브넷 마스크",
            "Máscara de subred", "Masque de sous-réseau", "Subnetzmaske", "Маска подсети", "Máscara de sub-rede"],
 "f_gw": ["默认网关", "預設閘道", "Default gateway", "デフォルト ゲートウェイ", "기본 게이트웨이",
          "Puerta de enlace", "Passerelle", "Standardgateway", "Основной шлюз", "Gateway padrão"],
 "f_dns1": ["主 DNS", "主 DNS", "Primary DNS", "優先 DNS", "기본 DNS",
            "DNS primario", "DNS primaire", "Primärer DNS", "Основной DNS", "DNS primário"],
 "f_dns2": ["备 DNS", "備用 DNS", "Secondary DNS", "代替 DNS", "보조 DNS",
            "DNS secundario", "DNS secondaire", "Sekundärer DNS", "Резервный DNS", "DNS secundário"],
 "f_dns_hint": ["DNS 留空表示不修改现有 DNS 设置。", "DNS 留空表示不修改現有 DNS 設定。",
                "Leave DNS blank to keep the current DNS settings.",
                "DNS を空にすると既存の DNS 設定を保持します。",
                "DNS를 비우면 기존 DNS 설정을 유지합니다.",
                "Deje el DNS vacío para conservar la configuración actual.",
                "Laissez le DNS vide pour conserver la configuration actuelle.",
                "DNS leer lassen, um die aktuellen Einstellungen zu behalten.",
                "Оставьте DNS пустым, чтобы сохранить текущие настройки.",
                "Deixe o DNS em branco para manter a configuração atual."],
 "type_static": ["静态 IP", "靜態 IP", "Static IP", "静的 IP", "고정 IP",
                 "IP estática", "IP statique", "Statische IP", "Статический IP", "IP estático"],
 "type_dhcp": ["自动获取 (DHCP)", "自動取得 (DHCP)", "Automatic (DHCP)", "自動取得 (DHCP)",
               "자동 (DHCP)", "Automático (DHCP)", "Automatique (DHCP)", "Automatisch (DHCP)",
               "Автоматически (DHCP)", "Automático (DHCP)"],
 "btn_save": ["保存", "儲存", "Save", "保存", "저장", "Guardar", "Enregistrer", "Speichern", "Сохранить", "Guardar"],
 "btn_cancel": ["取消", "取消", "Cancel", "キャンセル", "취소", "Cancelar", "Annuler", "Abbrechen", "Отмена", "Cancelar"],
 "err_input": ["请填写名称；静态配置需提供合法的 IP、掩码和网关。",
               "請填寫名稱；靜態設定需提供合法的 IP、遮罩和閘道。",
               "Enter a name. Static profiles need valid IP, mask and gateway.",
               "名前を入力してください。静的プロファイルには有効な IP・マスク・ゲートウェイが必要です。",
               "이름을 입력하세요. 고정 프로필에는 유효한 IP, 마스크, 게이트웨이가 필요합니다.",
               "Indique un nombre. Los perfiles estáticos requieren IP, máscara y puerta de enlace válidas.",
               "Saisissez un nom. Les profils statiques nécessitent une IP, un masque et une passerelle valides.",
               "Name eingeben. Statische Profile benötigen gültige IP, Maske und Gateway.",
               "Укажите имя. Для статического профиля нужны корректные IP, маска и шлюз.",
               "Informe um nome. Perfis estáticos exigem IP, máscara e gateway válidos."],
 "err_dup": ["已存在同名配置。", "已存在同名設定。", "A profile with this name already exists.",
             "同じ名前のプロファイルが既に存在します。", "같은 이름의 프로필이 이미 있습니다.",
             "Ya existe un perfil con ese nombre.", "Un profil portant ce nom existe déjà.",
             "Ein Profil mit diesem Namen existiert bereits.", "Профиль с таким именем уже существует.",
             "Já existe um perfil com esse nome."],
 "warn_title": ["提示", "提示", "Notice", "お知らせ", "알림", "Aviso", "Avis", "Hinweis",
                "Уведомление", "Aviso"],
 "warn_select": ["请先选择一个配置。", "請先選擇一個設定。", "Select a profile first.",
                 "プロファイルを選択してください。", "프로필을 먼저 선택하세요.",
                 "Seleccione un perfil primero.", "Sélectionnez d'abord un profil.",
                 "Bitte zuerst ein Profil auswählen.", "Сначала выберите профиль.",
                 "Selecione um perfil primeiro."],
 "warn_disconnected": ["网卡「{nic}」当前未连接。\n写入静态地址不会生效，还可能留下无效网关，已取消切换。\n\n若现在无法上网，请点「恢复网络」。",
                       "網卡「{nic}」目前未連線。\n寫入固定位址不會生效，還可能留下無效閘道，已取消切換。\n\n若現在無法上網，請按「復原網路」。",
                       "Adapter \"{nic}\" is not connected.\nA static address would not take effect and may leave an invalid gateway. Switch cancelled.\n\nIf you are offline now, click \"Repair network\".",
                       "アダプター「{nic}」は未接続です。\n静的アドレスは有効にならず、無効なゲートウェイが残る恐れがあるため中止しました。\n\nオフラインの場合は「ネットワークを修復」を押してください。",
                       "어댑터 '{nic}'이(가) 연결되지 않았습니다.\n고정 IP가 적용되지 않고 잘못된 게이트웨이가 남을 수 있어 취소했습니다.\n\n오프라인이면 '네트워크 복구'를 누르세요.",
                       "La tarjeta «{nic}» no está conectada.\nUna IP estática no tendría efecto y podría dejar una puerta de enlace inválida. Cambio cancelado.\n\nSi no tiene red, pulse «Reparar red».",
                       "La carte « {nic} » n'est pas connectée.\nUne IP statique serait sans effet et pourrait laisser une passerelle invalide. Basculement annulé.\n\nSi vous êtes hors ligne, cliquez sur « Réparer le réseau ».",
                       "Adapter „{nic}“ ist nicht verbunden.\nEine statische IP wäre wirkungslos und könnte ein ungültiges Gateway hinterlassen. Abgebrochen.\n\nBei Netzproblemen „Netzwerk reparieren“ klicken.",
                       "Адаптер «{nic}» не подключён.\nСтатический IP не будет действовать и может оставить недействительный шлюз. Переключение отменено.\n\nЕсли сети нет, нажмите «Восстановить сеть».",
                       "A placa «{nic}» não está ligada.\nUm IP estático não teria efeito e poderia deixar um gateway inválido. Alternância cancelada.\n\nSe estiver offline, clique em «Reparar rede»."],
 "warn_active_nic": ["当前正通过「{active}」上网，而此配置作用于「{nic}」。\n切换不会改变「{active}」，也不会让你连上目标网段。\n\n仍要继续吗？",
                     "目前正透過「{active}」上網，而此設定作用於「{nic}」。\n切換不會改變「{active}」，也不會讓你連上目標網段。\n\n仍要繼續嗎？",
                     "You are currently online via \"{active}\", but this profile targets \"{nic}\".\nSwitching will not change \"{active}\" and will not connect you to the target network.\n\nContinue anyway?",
                     "現在は「{active}」でインターネットに接続していますが、このプロファイルは「{nic}」用です。\n切り替えても「{active}」は変わらず、対象ネットワークにも接続できません。\n\n続けますか？",
                     "현재 '{active}'(으)로 인터넷에 연결되어 있지만 이 프로필은 '{nic}'용입니다.\n전환해도 '{active}'는 바뀌지 않으며 대상 네트워크에 연결되지 않습니다.\n\n계속할까요?",
                     "Ahora está en línea mediante «{active}», pero este perfil apunta a «{nic}».\nEl cambio no modificará «{active}» ni le conectará a la red de destino.\n\n¿Continuar de todos modos?",
                     "Vous êtes actuellement en ligne via « {active} », mais ce profil cible « {nic} ».\nLe basculement ne modifiera pas « {active} » et ne vous connectera pas au réseau cible.\n\nContinuer quand même ?",
                     "Sie sind derzeit über „{active}“ online, dieses Profil gilt aber für „{nic}“.\nDer Wechsel ändert „{active}“ nicht und verbindet Sie nicht mit dem Zielnetz.\n\nTrotzdem fortfahren?",
                     "Сейчас вы в сети через «{active}», а этот профиль предназначен для «{nic}».\nПереключение не изменит «{active}» и не подключит к целевой сети.\n\nВсё равно продолжить?",
                     "Está online através de «{active}», mas este perfil aponta para «{nic}».\nA alternância não altera «{active}» nem o liga à rede de destino.\n\nContinuar assim mesmo?"],
 "repair_title": ["恢复网络", "復原網路", "Repair network", "ネットワークの修復", "네트워크 복구",
                  "Reparar red", "Réparer le réseau", "Netzwerk reparieren",
                  "Восстановить сеть", "Reparar rede"],
 "repair_msg": ["将把网卡「{nic}」恢复为自动获取 IP / DNS 并重新获取地址。\n该网卡会短暂断线，通常用于修复「已连接，无 Internet」。\n\n确定继续吗？",
                "將把網卡「{nic}」復原為自動取得 IP / DNS 並重新取得位址。\n該網卡會短暫斷線，通常用於修復「已連線，沒有網際網路」。\n\n確定繼續嗎？",
                "This restores adapter \"{nic}\" to DHCP for IP and DNS, then renews the lease.\nThe adapter drops briefly. Use this to fix \"Connected, no Internet\".\n\nContinue?",
                "アダプター「{nic}」の IP / DNS を自動取得に戻し、アドレスを再取得します。\n一時的に切断されます。「接続済み、インターネットなし」の修復に使用します。\n\n続けますか？",
                "어댑터 '{nic}'의 IP / DNS를 자동 획득으로 되돌리고 주소를 갱신합니다.\n잠시 끊깁니다. '연결됨, 인터넷 없음' 복구에 사용합니다.\n\n계속할까요?",
                "Esto restaura «{nic}» a DHCP para IP y DNS y renueva la concesión.\nLa tarjeta se desconecta brevemente. Sirve para corregir «Conectado, sin Internet».\n\n¿Continuar?",
                "Ceci remet « {nic} » en DHCP pour IP et DNS, puis renouvelle le bail.\nLa carte se déconnecte brièvement. Corrige « Connecté, pas d'Internet ».\n\nContinuer ?",
                "Damit wird „{nic}“ für IP und DNS auf DHCP zurückgesetzt und die Adresse erneuert.\nDie Karte wird kurz getrennt. Behebt „Verbunden, kein Internet“.\n\nFortfahren?",
                "Адаптер «{nic}» будет возвращён на DHCP для IP и DNS, адрес обновлён.\nСоединение кратковременно прервётся. Исправляет «Подключено, без Интернета».\n\nПродолжить?",
                "Isto repõe «{nic}» em DHCP para IP e DNS e renova o endereço.\nA placa desliga por instantes. Corrige «Ligado, sem Internet».\n\nContinuar?"],
 "repair_done": ["已恢复为自动获取，请稍等几秒让地址生效。\n\n{detail}",
                 "已復原為自動取得，請稍等幾秒讓位址生效。\n\n{detail}",
                 "Restored to DHCP. Allow a few seconds for the address to take effect.\n\n{detail}",
                 "自動取得に戻しました。アドレスが有効になるまで数秒お待ちください。\n\n{detail}",
                 "자동 획득으로 복원했습니다. 주소가 적용될 때까지 잠시 기다리세요.\n\n{detail}",
                 "Restaurado a DHCP. Espere unos segundos a que la dirección tenga efecto.\n\n{detail}",
                 "Rétabli en DHCP. Patientez quelques secondes.\n\n{detail}",
                 "Auf DHCP zurückgesetzt. Bitte einige Sekunden warten.\n\n{detail}",
                 "Восстановлено на DHCP. Подождите несколько секунд.\n\n{detail}",
                 "Reposto em DHCP. Aguarde alguns segundos.\n\n{detail}"],
 "warn_admin": ["修改 IP 需要管理员权限，请在 UAC 弹窗中点击「是」。",
                "修改 IP 需要系統管理員權限，請在 UAC 視窗中按「是」。",
                "Administrator rights are required. Click Yes in the UAC prompt.",
                "IP の変更には管理者権限が必要です。UAC で「はい」を選んでください。",
                "IP 변경에는 관리자 권한이 필요합니다. UAC에서 '예'를 누르세요.",
                "Se requieren permisos de administrador. Pulse Sí en el aviso de UAC.",
                "Droits administrateur requis. Cliquez sur Oui dans l'invite UAC.",
                "Administratorrechte erforderlich. Im UAC-Dialog auf Ja klicken.",
                "Требуются права администратора. Нажмите «Да» в окне UAC.",
                "São necessários privilégios de administrador. Clique em Sim no aviso UAC."],
 "cfg_dhcp_name": ["自动获取 (DHCP)", "自動取得 (DHCP)", "Automatic (DHCP)", "自動取得 (DHCP)",
                   "자동 (DHCP)", "Automático (DHCP)", "Automatique (DHCP)", "Automatisch (DHCP)",
                   "Автоматически (DHCP)", "Automático (DHCP)"],
}

_T.update({
 "hint": ["双击某一行即可切换；程序只修改该行选中的网卡，其他网卡一律不动。",
          "按兩下某一列即可切換；程式只修改該列選中的網卡，其他網卡一律不動。",
          "Double-click a row to switch. Only the adapter selected in that row is changed; all others stay untouched.",
          "行をダブルクリックで切り替えます。変更するのはその行のアダプターだけで、他は一切変更しません。",
          "행을 더블클릭하면 전환합니다. 해당 행의 어댑터만 변경되고 다른 어댑터는 건드리지 않습니다.",
          "Doble clic para cambiar. Solo se modifica el adaptador de esa fila; los demás no se tocan.",
          "Double-cliquez pour basculer. Seule la carte de cette ligne est modifiée, les autres restent intactes.",
          "Doppelklick wechselt. Nur der Adapter dieser Zeile wird geändert, alle anderen bleiben unberührt.",
          "Двойной щелчок переключает. Изменяется только адаптер этой строки, остальные не затрагиваются.",
          "Clique duas vezes para alternar. Só a placa desta linha é alterada, as demais ficam intactas."],
 "confirm_msg": ["""确定要切换到以下配置吗？

名称：{name}
IP：{ip}
网关：{gw}
网卡：{nic}

仅修改此网卡，其他网卡保持不变。
切换前的 IP / 网关 / DNS 会临时记录到最后一行，关闭程序后消失。""",
                 """確定要切換到以下設定嗎？

名稱：{name}
IP：{ip}
閘道：{gw}
網卡：{nic}

僅修改此網卡，其他網卡保持不變。
切換前的 IP / 閘道 / DNS 會臨時記錄到最後一列，關閉程式後消失。""",
                 """Switch to this profile?

Name: {name}
IP: {ip}
Gateway: {gw}
Adapter: {nic}

Only this adapter is modified; all others stay untouched.
The previous IP / gateway / DNS is kept as a temporary last row and disappears when you close the app.""",
                 """このプロファイルに切り替えますか？

名前：{name}
IP：{ip}
ゲートウェイ：{gw}
アダプター：{nic}

このアダプターのみ変更し、他は一切変更しません。
切替前の IP / ゲートウェイ / DNS は最後の行に一時記録され、終了すると消えます。""",
                 """이 프로필로 전환할까요?

이름: {name}
IP: {ip}
게이트웨이: {gw}
어댑터: {nic}

이 어댑터만 변경하며 다른 어댑터는 그대로 둡니다.
전환 전 IP / 게이트웨이 / DNS 는 마지막 행에 임시 기록되고 프로그램을 닫으면 사라집니다.""",
                 """¿Cambiar a este perfil?

Nombre: {name}
IP: {ip}
Puerta de enlace: {gw}
Adaptador: {nic}

Solo se modifica este adaptador; los demás no se tocan.
La IP / puerta de enlace / DNS anterior se guarda como última fila temporal y desaparece al cerrar.""",
                 """Basculer vers ce profil ?

Nom : {name}
IP : {ip}
Passerelle : {gw}
Carte : {nic}

Seule cette carte est modifiée ; les autres restent intactes.
L'IP / passerelle / DNS précédente est gardée en dernière ligne temporaire et disparaît à la fermeture.""",
                 """Zu diesem Profil wechseln?

Name: {name}
IP: {ip}
Gateway: {gw}
Adapter: {nic}

Nur dieser Adapter wird geändert, alle anderen bleiben unberührt.
Die vorherige IP / Gateway / DNS wird als temporäre letzte Zeile gespeichert und verschwindet beim Schließen.""",
                 """Переключиться на этот профиль?

Имя: {name}
IP: {ip}
Шлюз: {gw}
Адаптер: {nic}

Изменяется только этот адаптер, остальные не затрагиваются.
Прежние IP / шлюз / DNS сохраняются временной последней строкой и исчезают при закрытии.""",
                 """Alternar para este perfil?

Nome: {name}
IP: {ip}
Gateway: {gw}
Adaptador: {nic}

Só esta placa é alterada; as demais ficam intactas.
O IP / gateway / DNS anterior fica na última linha temporária e desaparece ao fechar."""],
 "step4": ["应用本网卡 DNS", "套用本網卡 DNS", "Applying DNS for this adapter",
           "このアダプターの DNS を適用", "이 어댑터 DNS 적용", "Aplicando DNS de este adaptador",
           "Application du DNS de cette carte", "DNS dieses Adapters anwenden",
           "Применение DNS этого адаптера", "A aplicar DNS desta placa"],
 "fail_msg": ["""在「{step}」步骤出错：
{error}

切换前配置已临时记录在列表最后一行（仅内存，不写入磁盘），可点击该行还原。其他网卡未做改动。""",
              """在「{step}」步驟發生錯誤：
{error}

切換前設定已臨時記錄在列表最後一列（僅記憶體，不寫入磁碟），可點該列還原。其他網卡未更動。""",
              """Failed at "{step}":
{error}

The pre-switch config is kept as a temporary last row (memory only, never written to disk). Click that row to restore it. Other adapters were not touched.""",
              """「{step}」でエラー：
{error}

切替前の設定は最後の行に一時記録されています（メモリのみ、ディスクには書き込みません）。その行で復元できます。他のアダプターは未変更です。""",
              """'{step}' 단계에서 오류:
{error}

전환 전 구성은 마지막 행에 임시 기록됩니다(메모리만, 디스크에 저장 안 함). 해당 행으로 복원할 수 있습니다. 다른 어댑터는 변경되지 않았습니다.""",
              """Error en «{step}»:
{error}

La configuración previa está en la última fila temporal (solo memoria, nunca en disco). Pulse esa fila para restaurarla. Las demás tarjetas no se modificaron.""",
              """Échec à « {step} » :
{error}

La configuration précédente est dans la dernière ligne temporaire (mémoire uniquement, jamais sur disque). Cliquez sur cette ligne pour restaurer. Les autres cartes n'ont pas été modifiées.""",
              """Fehler bei „{step}“:
{error}

Die vorherige Konfiguration steht in der temporären letzten Zeile (nur Speicher, nie auf Datenträger). Diese Zeile stellt sie wieder her. Andere Adapter wurden nicht geändert.""",
              """Ошибка на шаге «{step}»:
{error}

Конфигурация до переключения — временная последняя строка (только память, не записывается на диск). Нажмите её для восстановления. Другие адаптеры не изменены.""",
              """Falha em «{step}»:
{error}

A configuração anterior está na última linha temporária (apenas memória, nunca em disco). Clique nessa linha para restaurar. As outras placas não foram alteradas."""],
 "warn_disconnected": ["""网卡「{nic}」当前未连接。
写入静态地址暂时不会生效，但不会改动其他网卡。

仍要继续吗？""",
                       """網卡「{nic}」目前未連線。
寫入固定位址暫時不會生效，但不會更動其他網卡。

仍要繼續嗎？""",
                       """Adapter "{nic}" is not connected.
A static address will not take effect yet, but no other adapter will be changed.

Continue anyway?""",
                       """アダプター「{nic}」は未接続です。
静的アドレスはまだ有効になりませんが、他のアダプターは変更しません。

続けますか？""",
                       """어댑터 '{nic}'이(가) 연결되지 않았습니다.
고정 IP는 아직 적용되지 않지만 다른 어댑터는 변경하지 않습니다.

계속할까요?""",
                       """La tarjeta «{nic}» no está conectada.
La IP estática no tendrá efecto aún, pero no se cambiará ninguna otra tarjeta.

¿Continuar?""",
                       """La carte « {nic} » n'est pas connectée.
L'IP statique ne sera pas encore active, mais aucune autre carte ne sera modifiée.

Continuer ?""",
                       """Adapter „{nic}“ ist nicht verbunden.
Die statische IP wird noch nicht wirksam, aber kein anderer Adapter wird geändert.

Trotzdem fortfahren?""",
                       """Адаптер «{nic}» не подключён.
Статический IP пока не заработает, но другие адаптеры изменены не будут.

Всё равно продолжить?""",
                       """A placa «{nic}» não está ligada.
O IP estático ainda não terá efeito, mas nenhuma outra placa será alterada.

Continuar?"""],
 "col_dns": ["DNS", "DNS", "DNS", "DNS", "DNS", "DNS", "DNS", "DNS", "DNS", "DNS"],
 "scanning": ["正在扫描网卡…", "正在掃描網卡…", "Scanning adapters…", "アダプターをスキャン中…",
              "어댑터 스캔 중…", "Escaneando tarjetas…", "Analyse des cartes…",
              "Adapter werden gescannt…", "Сканирование адаптеров…", "A analisar placas…"],
 "scan_label": ["已扫描到 {n} 个网卡", "已掃描到 {n} 個網卡", "Detected {n} adapters",
                "{n} 個のアダプターを検出", "어댑터 {n}개 감지", "{n} tarjetas detectadas",
                "{n} cartes détectées", "{n} Adapter erkannt", "Обнаружено адаптеров: {n}",
                "{n} placas detetadas"],
 "btn_nics": ["网卡清单", "網卡清單", "Adapter list", "アダプター一覧", "어댑터 목록",
              "Lista de tarjetas", "Liste des cartes", "Adapterliste", "Список адаптеров",
              "Lista de placas"],
 "temp_hint": ["已将切换前的 IP / 网关 / DNS 临时记录到最后一行；仅存内存，不写入磁盘，关闭程序即消失。",
               "已將切換前的 IP / 閘道 / DNS 臨時記錄到最後一列；僅存記憶體，不寫入磁碟，關閉程式即消失。",
               "Previous IP / gateway / DNS saved as the temporary last row. Memory only, never written to disk; it disappears when you close the app.",
               "切替前の IP / ゲートウェイ / DNS を最後の行に一時記録しました。メモリのみでディスクには書かず、終了すると消えます。",
               "전환 전 IP / 게이트웨이 / DNS 를 마지막 행에 임시 기록했습니다. 메모리에만 두며 디스크에 저장하지 않고 종료 시 사라집니다.",
               "IP / puerta de enlace / DNS anteriores guardados en la última fila temporal. Solo memoria, nunca en disco; desaparece al cerrar.",
               "IP / passerelle / DNS précédents enregistrés dans la dernière ligne temporaire. Mémoire uniquement, jamais sur disque ; disparaît à la fermeture.",
               "Vorherige IP / Gateway / DNS als temporäre letzte Zeile gespeichert. Nur im Speicher, nie auf Datenträger; verschwindet beim Schließen.",
               "Прежние IP / шлюз / DNS сохранены временной последней строкой. Только в памяти, не на диске; исчезает при закрытии.",
               "IP / gateway / DNS anteriores guardados na última linha temporária. Apenas memória, nunca em disco; desaparece ao fechar."],
 "temp_tag": ["临时", "臨時", "Temporary", "一時", "임시", "Temporal", "Temporaire",
              "Temporär", "Временная", "Temporária"],
 "temp_readonly": ["这是临时记录，不可修改；关闭程序后自动消失。", "這是臨時記錄，不可修改；關閉程式後自動消失。",
                   "This is a temporary record and cannot be edited. It disappears when you close the app.",
                   "一時記録のため編集できません。終了すると消えます。",
                   "임시 기록은 수정할 수 없으며 프로그램을 닫으면 사라집니다.",
                   "Es un registro temporal, no se puede editar. Desaparece al cerrar.",
                   "Enregistrement temporaire, non modifiable. Disparaît à la fermeture.",
                   "Temporärer Eintrag, nicht bearbeitbar. Verschwindet beim Schließen.",
                   "Это временная запись, её нельзя изменить. Исчезает при закрытии.",
                   "Registo temporário, não editável. Desaparece ao fechar."],
 "restore_title": ["还原切换前配置", "還原切換前設定", "Restore previous config", "切替前の設定を復元",
                   "전환 전 구성 복원", "Restaurar configuración previa", "Restaurer la configuration précédente",
                   "Vorherige Konfiguration wiederherstellen", "Восстановить прежнюю конфигурацию",
                   "Restaurar configuração anterior"],
 "restore_msg": ["""将把网卡「{nic}」还原为切换前配置：

IP：{ip}
网关：{gw}
DNS：{dns}

仅修改这一个网卡。确定继续吗？""",
                 """將把網卡「{nic}」還原為切換前設定：

IP：{ip}
閘道：{gw}
DNS：{dns}

僅修改這一個網卡。確定繼續嗎？""",
                 """Restore adapter "{nic}" to its pre-switch config:

IP: {ip}
Gateway: {gw}
DNS: {dns}

Only this adapter is modified. Continue?""",
                 """アダプター「{nic}」を切替前の設定に復元します：

IP：{ip}
ゲートウェイ：{gw}
DNS：{dns}

このアダプターのみ変更します。続けますか？""",
                 """어댑터 '{nic}'을(를) 전환 전 구성으로 복원합니다:

IP: {ip}
게이트웨이: {gw}
DNS: {dns}

이 어댑터만 변경합니다. 계속할까요?""",
                 """Restaurar «{nic}» a su configuración previa:

IP: {ip}
Puerta de enlace: {gw}
DNS: {dns}

Solo se modifica esta tarjeta. ¿Continuar?""",
                 """Restaurer « {nic} » à la configuration précédente :

IP : {ip}
Passerelle : {gw}
DNS : {dns}

Seule cette carte est modifiée. Continuer ?""",
                 """„{nic}“ auf die vorherige Konfiguration zurücksetzen:

IP: {ip}
Gateway: {gw}
DNS: {dns}

Nur dieser Adapter wird geändert. Fortfahren?""",
                 """Восстановить «{nic}» до прежней конфигурации:

IP: {ip}
Шлюз: {gw}
DNS: {dns}

Изменяется только этот адаптер. Продолжить?""",
                 """Restaurar «{nic}» à configuração anterior:

IP: {ip}
Gateway: {gw}
DNS: {dns}

Só esta placa é alterada. Continuar?"""],
 "others_unchanged": ["其他 {n} 个网卡配置未改动", "其他 {n} 個網卡設定未更動",
                      "Other {n} adapters unchanged", "他の {n} 個のアダプターは未変更",
                      "다른 어댑터 {n}개 변경 없음", "Otras {n} tarjetas sin cambios",
                      "{n} autres cartes inchangées", "{n} weitere Adapter unverändert",
                      "Остальные адаптеры ({n}) не изменены", "Outras {n} placas inalteradas"],
 "others_changed": ["检测到其他网卡配置变化：{names}", "偵測到其他網卡設定變化：{names}",
                    "Other adapters changed: {names}", "他のアダプターに変化：{names}",
                    "다른 어댑터 변경 감지: {names}", "Otras tarjetas modificadas: {names}",
                    "Autres cartes modifiées : {names}", "Andere Adapter geändert: {names}",
                    "Изменены другие адаптеры: {names}", "Outras placas alteradas: {names}"],
})

for _k, _v in _T.items():
    assert len(_v) == len(LANGS), (_k, len(_v))
TR = {lg: {k: v[i] for k, v in _T.items()} for i, lg in enumerate(LANGS)}


def tr(lang, key, **kw):
    s = TR.get(lang, TR["zh-CN"]).get(key) or TR["en"].get(key, key)
    try:
        return s.format(**kw) if kw else s
    except Exception:
        return s


# ---------------------------------------------------------------- 配置
def config_path():
    d = Path(os.environ.get("APPDATA") or os.path.expanduser("~")) / "IPSwitcher"
    try:
        d.mkdir(parents=True, exist_ok=True)
        return d / "config.json"
    except Exception:
        return APP_DIR / "ipswitcher_config.json"


CFG_PATH = config_path()


def default_profiles():
    return [
        {"name": "192.168.1.0/24", "type": "static", "nic": "以太网",
         "ip": "192.168.1.123", "mask": "255.255.255.0", "gw": "192.168.1.1",
         "dns1": "", "dns2": ""},
    ]


def load_cfg():
    try:
        d = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    if not isinstance(d.get("profiles"), list):
        d["profiles"] = default_profiles()
    if d.get("language") not in LANGS:
        d["language"] = "zh-CN"
    return d


def save_cfg(d):
    try:
        CFG_PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        QMessageBox.warning(None, "IO", str(e))


# ---------------------------------------------------------------- 系统命令
def run_cmd(args, timeout=25):
    """无黑窗地执行控制台命令（--windowed 程序必须为子进程隐藏控制台）"""
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return subprocess.run(
        args, capture_output=True, stdin=subprocess.DEVNULL,
        creationflags=0x08000000, startupinfo=si, timeout=timeout,
    )


def decode_out(b):
    if not b:
        return ""
    for enc in ("utf-8", "gbk", "utf-16-le"):
        try:
            return b.decode(enc)
        except Exception:
            pass
    return b.decode("utf-8", errors="replace")


def list_nics():
    try:
        r = run_cmd(["netsh", "interface", "show", "interface"], timeout=12)
        names = []
        for line in decode_out(r.stdout).splitlines():
            s = line.strip()
            if not re.match(r"^(已启用|已禁用|Enabled|Disabled)", s):
                continue
            parts = re.split(r"\s{2,}", s)
            if len(parts) >= 4 and parts[-1]:
                names.append(parts[-1])
        if "以太网" in names:
            names.remove("以太网")
        names.insert(0, "以太网")
        return names
    except Exception:
        return ["以太网"]


def nic_states():
    """返回 {网卡名: 'up' / 'down'}，用于避免向断开的网卡写静态地址"""
    states = {}
    try:
        r = run_cmd(["netsh", "interface", "show", "interface"], timeout=12)
        for line in decode_out(r.stdout).splitlines():
            s = line.strip()
            if not s or set(s) <= {"-"}:
                continue
            parts = re.split(r"\s{2,}", s)
            if len(parts) < 4:
                continue
            name, st = parts[-1], parts[1]
            if ("已断开" in st or "已禁用" in st
                    or "Disconnected" in st or "Disabled" in st):
                states[name] = "down"
            elif "已连接" in st or "Connected" in st:
                states[name] = "up"
    except Exception:
        pass
    return states


def has_default_route():
    """活动路由表里是否还存在 IPv4 默认路由（仅看『活动路由』段，不含持久路由）"""
    try:
        r = run_cmd(["route", "print", "-4"], timeout=12)
        s = decode_out(r.stdout)
        for marker in ("永久路由", "Persistent Routes"):
            if marker in s:
                s = s.split(marker)[0]
                break
        return bool(re.search(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s", s, re.M))
    except Exception:
        return True  # 检测不了时不要误报


def active_nic():
    """当前最优默认路由所在网卡名；检测不到返回 None"""
    try:
        ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
              "$r = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | "
              "Sort-Object RouteMetric | Select-Object -First 1; "
              "if ($r) { (Get-NetIPConfiguration -InterfaceIndex $r.ifIndex "
              "-ErrorAction SilentlyContinue).InterfaceAlias }")
        r = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=20)
        s = decode_out(r.stdout).strip()
        return s.splitlines()[-1].strip() if s else None
    except Exception:
        return None


def parse_nic_config(block):
    """解析 netsh show config 的单个接口块（IP / 掩码 / 网关 / DNS / DHCP 状态）"""
    d = {"type": "dhcp", "ip": "", "mask": "255.255.255.0",
         "gw": "", "dns": [], "dns_static": False}
    m = re.search(r"DHCP[^:：\n]*[:：]\s*(是|否|Yes|No)", block, re.I)
    if m and m.group(1) in ("否", "No"):
        d["type"] = "static"
    m = re.search(r"(?:IP\s*地址|IP\s*Address)\s*[:：]\s*((?:\d{1,3}\.){3}\d{1,3})", block, re.I)
    if m:
        d["ip"] = m.group(1)
    m = re.search(r"(?:掩码|mask)\s*[:：]?\s*((?:\d{1,3}\.){3}\d{1,3})", block, re.I)
    if m:
        d["mask"] = m.group(1)
    m = re.search(r"(?:默认网关|Default\s*Gateway)\s*[:：]\s*((?:\d{1,3}\.){3}\d{1,3})", block, re.I)
    if m:
        d["gw"] = m.group(1)
    lines = block.splitlines()
    for i, line in enumerate(lines):
        if re.search(r"DNS\s*服务器|DNS\s*Servers|DNS servers", line, re.I):
            seg = "\n".join(lines[i:i + 3])
            d["dns"] = re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", seg)[:2]
            d["dns_static"] = bool(re.search(r"静态配置|Statically", line))
            break
    return d


def snapshot_all():
    """一次只读扫描所有网卡的 IPv4 配置，用于临时记录和『其他网卡未改动』校验"""
    result = {}
    try:
        r = run_cmd(["netsh", "interface", "ip", "show", "config"], timeout=20)
        pat = re.compile(
            r'^\s*(?:接口\s+"([^"]+)"\s*的?配置|Configuration for interface\s+"([^"]+)")', re.I)
        cur, buf = None, []
        for line in decode_out(r.stdout).splitlines():
            m = pat.match(line)
            if m:
                if cur:
                    result[cur] = _finish_block("\n".join(buf))
                cur = m.group(1) or m.group(2)
                buf = [line]
            elif cur:
                buf.append(line)
        if cur:
            result[cur] = _finish_block("\n".join(buf))
    except Exception:
        pass
    return result


def _finish_block(block):
    d = parse_nic_config(block)
    d["text"] = re.sub(r"\s+", " ", block).strip()
    return d


def capture_nic(nic):
    """读取单块网卡切换前的配置，纯内存，不落盘"""
    return snapshot_all().get(
        nic, {"type": "dhcp", "ip": "", "mask": "255.255.255.0",
              "gw": "", "dns": [], "dns_static": False, "text": ""})


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


# ---------------------------------------------------------------- 切换线程
class SwitchWorker(QThread):
    """只修改 profile 里指定的那一块网卡；所有写命令都带 name=<目标网卡>"""
    progressed = Signal(int, str)
    succeeded = Signal(str, str, str)
    failed = Signal(str, str, str)

    def __init__(self, profile, lang):
        super().__init__()
        self.p = dict(profile)
        self.lang = lang

    def t(self, key):
        return tr(self.lang, key)

    def fail(self, step_key, err):
        self.failed.emit(self.t(step_key), err.strip()[:600], "")

    def others_report(self, before, after, nic):
        others = [n for n in before if n != nic]
        changed = [n for n in others
                   if before[n]["text"] != after.get(n, {}).get("text", "")]
        if changed:
            return self.t("others_changed").format(names=", ".join(changed))
        return self.t("others_unchanged").format(n=len(others))

    def run(self):
        nic = self.p.get("nic") or "以太网"
        tag = "name=" + nic
        try:
            self.progressed.emit(5, self.t("step1"))
            # 切换前快照只保存在内存里，不写任何文件
            before = snapshot_all()
            if nic not in before:
                self.fail("step2", "找不到网卡：" + nic)
                return

            self.progressed.emit(22, self.t("step2"))
            # 严禁任何跨网卡命令：route delete 0.0.0.0 / ipconfig /renew(全体)
            # / 删除其他网卡的持久路由 / 全量 netsh -f 还原，一律不执行。

            self.progressed.emit(42, self.t("step3"))
            if self.p.get("type") == "dhcp":
                r = run_cmd(["netsh", "interface", "ip", "set", "address", tag, "dhcp"])
            else:
                gw = self.p.get("gw") or "none"
                r = run_cmd(["netsh", "interface", "ip", "set", "address", tag,
                             "static", self.p["ip"], self.p["mask"], gw, "1"])
            if r.returncode != 0:
                self.fail("step3", decode_out(r.stderr) or decode_out(r.stdout))
                return

            self.progressed.emit(66, self.t("step4"))
            dns1 = (self.p.get("dns1") or "").strip()
            dns2 = (self.p.get("dns2") or "").strip()
            mode = self.p.get("dns_mode") or ""
            if not mode:
                if self.p.get("type") == "dhcp":
                    mode = "dhcp"
                elif dns1:
                    mode = "static"
                else:
                    mode = "keep"
            if mode == "dhcp":
                run_cmd(["netsh", "interface", "ip", "set", "dnsservers", tag, "dhcp"])
            elif mode == "static" and dns1:
                r = run_cmd(["netsh", "interface", "ip", "set", "dnsservers", tag,
                             "static", dns1, "primary"])
                if r.returncode != 0:
                    self.fail("step4", decode_out(r.stderr) or decode_out(r.stdout))
                    return
                if dns2:
                    run_cmd(["netsh", "interface", "ip", "add", "dnsservers", tag,
                             dns2, "index=2"])
            elif mode == "none":
                run_cmd(["netsh", "interface", "ipv4", "delete", "dnsservers", tag, "all"])

            self.progressed.emit(86, self.t("step5"))
            v = run_cmd(["netsh", "interface", "ip", "show", "config", tag])
            detail = decode_out(v.stdout).strip()
            detail += "\n\n" + self.others_report(before, snapshot_all(), nic)

            ip_label = self.t("cfg_dhcp_name") if self.p.get("type") == "dhcp" else self.p["ip"]
            gw_label = "-" if self.p.get("type") == "dhcp" else (self.p.get("gw") or "-")
            self.progressed.emit(100, self.t("done_title"))
            self.succeeded.emit(ip_label, gw_label, detail[:900])
        except Exception:
            self.fail("step3", traceback.format_exc())


class RepairWorker(QThread):
    """应急恢复：只把选中的一块网卡改回 DHCP，不触碰其他网卡"""
    progressed = Signal(int, str)
    succeeded = Signal(str)
    failed = Signal(str, str)

    def __init__(self, nic, lang):
        super().__init__()
        self.nic = nic or "以太网"
        self.lang = lang

    def t(self, key):
        return tr(self.lang, key)

    def run(self):
        tag = "name=" + self.nic
        try:
            before = snapshot_all()
            self.progressed.emit(20, self.t("rep_step1"))
            r = run_cmd(["netsh", "interface", "ip", "set", "address", tag, "dhcp"])
            if r.returncode != 0:
                self.failed.emit(self.t("rep_step1"), decode_out(r.stderr) or decode_out(r.stdout))
                return
            self.progressed.emit(50, self.t("rep_step2"))
            run_cmd(["netsh", "interface", "ip", "set", "dnsservers", tag, "dhcp"])
            self.progressed.emit(75, self.t("rep_step3"))
            try:
                run_cmd(["ipconfig", "/renew", self.nic], timeout=25)
            except Exception:
                pass
            v = run_cmd(["netsh", "interface", "ip", "show", "config", tag])
            detail = decode_out(v.stdout).strip()
            others = [n for n in before if n != self.nic]
            after = snapshot_all()
            changed = [n for n in others if before[n]["text"] != after.get(n, {}).get("text", "")]
            report = (self.t("others_changed").format(names=", ".join(changed)) if changed
                      else self.t("others_unchanged").format(n=len(others)))
            detail += "\n\n" + report
            self.progressed.emit(100, self.t("done_title"))
            self.succeeded.emit(detail[:900])
        except Exception:
            self.failed.emit(self.t("rep_step3"), traceback.format_exc())


# ---------------------------------------------------------------- 编辑对话框
class ProfileDialog(QDialog):
    def __init__(self, parent, lang, nics, profile=None, existing=None):
        super().__init__(parent)
        self.lang = lang
        self.existing = existing or []
        self.editing = profile is not None
        self.setWindowTitle(tr(lang, "dlg_edit" if self.editing else "dlg_add"))
        self.setMinimumWidth(430)
        p = profile or {"name": "", "type": "static", "nic": "以太网",
                        "ip": "", "mask": "255.255.255.0", "gw": "", "dns1": "", "dns2": ""}

        form = QFormLayout()
        self.e_name = QLineEdit(p["name"])
        self.c_type = QComboBox()
        self.c_type.addItem(tr(lang, "type_static"), "static")
        self.c_type.addItem(tr(lang, "type_dhcp"), "dhcp")
        self.c_type.setCurrentIndex(1 if p.get("type") == "dhcp" else 0)
        self.c_nic = QComboBox()
        self.c_nic.setEditable(False)
        self.c_nic.addItems(nics)
        if p.get("nic") and p["nic"] not in nics:
            self.c_nic.addItem(p["nic"])
        self.c_nic.setCurrentText(p.get("nic") or "以太网")
        self.e_ip = QLineEdit(p.get("ip", ""))
        self.e_mask = QLineEdit(p.get("mask", ""))
        self.e_gw = QLineEdit(p.get("gw", ""))
        self.e_dns1 = QLineEdit(p.get("dns1", ""))
        self.e_dns2 = QLineEdit(p.get("dns2", ""))
        self.lbl_hint = QLabel(tr(lang, "f_dns_hint"))
        self.lbl_hint.setWordWrap(True)

        self.fields = {}
        for key, w in (("f_name", self.e_name), ("f_type", self.c_type), ("f_nic", self.c_nic),
                       ("f_ip", self.e_ip), ("f_mask", self.e_mask), ("f_gw", self.e_gw),
                       ("f_dns1", self.e_dns1), ("f_dns2", self.e_dns2)):
            lbl = QLabel(tr(lang, key))
            form.addRow(lbl, w)
            self.fields[key] = lbl
        form.addRow("", self.lbl_hint)

        self.btn_save = QPushButton(tr(lang, "btn_save"))
        self.btn_cancel = QPushButton(tr(lang, "btn_cancel"))
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.btn_save)
        row.addWidget(self.btn_cancel)

        root = QVBoxLayout(self)
        root.addLayout(form)
        root.addLayout(row)
        self.btn_save.clicked.connect(self.on_save)
        self.btn_cancel.clicked.connect(self.reject)
        self.c_type.currentIndexChanged.connect(self.on_type)
        self.result_data = None
        self.on_type()

    def on_type(self):
        dhcp = self.c_type.currentData() == "dhcp"
        for w in (self.e_ip, self.e_mask, self.e_gw, self.e_dns1, self.e_dns2):
            w.setEnabled(not dhcp)

    def on_save(self):
        name = self.e_name.text().strip()
        typ = self.c_type.currentData()
        if not name:
            QMessageBox.warning(self, tr(self.lang, "warn_title"), tr(self.lang, "err_input"))
            return
        others = self.existing
        if any(x == name for x in others):
            QMessageBox.warning(self, tr(self.lang, "warn_title"), tr(self.lang, "err_dup"))
            return
        d = {"name": name, "type": typ, "nic": self.c_nic.currentText().strip() or "以太网",
             "ip": self.e_ip.text().strip(), "mask": self.e_mask.text().strip(),
             "gw": self.e_gw.text().strip(), "dns1": self.e_dns1.text().strip(),
             "dns2": self.e_dns2.text().strip()}
        if typ == "static":
            try:
                ipaddress.IPv4Address(d["ip"])
                ipaddress.IPv4Network("0.0.0.0/" + d["mask"])
                ipaddress.IPv4Address(d["gw"])
                for k in ("dns1", "dns2"):
                    if d[k]:
                        ipaddress.IPv4Address(d[k])
            except Exception:
                QMessageBox.warning(self, tr(self.lang, "warn_title"), tr(self.lang, "err_input"))
                return
        self.result_data = d
        self.accept()


QSS = """
QWidget { font-family: 'Microsoft YaHei UI', 'Segoe UI', sans-serif; }
QPushButton { padding: 6px 14px; }
QPushButton#primary { background-color: #2f6fd0; color: #ffffff; border: none;
                      border-radius: 4px; padding: 7px 18px; }
QPushButton#primary:hover { background-color: #255cab; }
QPushButton#primary:disabled { background-color: #9db8dd; }
QTableWidget { alternate-background-color: #f7f9fc; selection-background-color: #d6e6ff;
               selection-color: #102a43; gridline-color: #e1e6ed; }
QProgressBar { border: 1px solid #cfd8e3; border-radius: 4px; text-align: center; height: 18px; }
QProgressBar::chunk { background-color: #2f6fd0; }
QLabel#hint { color: #5b6b7f; }
QLabel#temp { color: #2f6fd0; }
"""


# ---------------------------------------------------------------- 主窗口
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_cfg()
        save_cfg(self.cfg)
        self.lang = self.cfg["language"]
        self.worker = None
        self.busy = False
        self.temp_profiles = []
        self.nics = []
        self.states = {}
        self.active = None
        self.resize(900, 470)
        self.build_ui()
        self.retranslate()
        self.lbl_scan.setText(tr(self.lang, "scanning"))
        QTimer.singleShot(60, self.scan_nics)

    def build_ui(self):
        c = QWidget()
        self.setCentralWidget(c)
        root = QVBoxLayout(c)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        top = QHBoxLayout()
        self.lbl_scan = QLabel()
        self.btn_nics = QPushButton()
        self.lbl_lang = QLabel()
        self.cb_lang = QComboBox()
        self.cb_lang.addItems(LANG_LABELS)
        self.cb_lang.setCurrentIndex(LANGS.index(self.lang))
        top.addWidget(self.lbl_scan)
        top.addWidget(self.btn_nics)
        top.addStretch()
        top.addWidget(self.lbl_lang)
        top.addWidget(self.cb_lang)
        root.addLayout(top)

        self.table = QTableWidget(0, 6)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.cellDoubleClicked.connect(lambda *_: self.on_switch())
        root.addWidget(self.table, 1)

        self.lbl_hint = QLabel()
        self.lbl_hint.setObjectName("hint")
        self.lbl_hint.setWordWrap(True)
        root.addWidget(self.lbl_hint)

        self.lbl_temp = QLabel("")
        self.lbl_temp.setObjectName("temp")
        self.lbl_temp.setWordWrap(True)
        root.addWidget(self.lbl_temp)

        row = QHBoxLayout()
        self.btn_add = QPushButton()
        self.btn_edit = QPushButton()
        self.btn_del = QPushButton()
        self.btn_repair = QPushButton()
        self.btn_switch = QPushButton()
        self.btn_switch.setObjectName("primary")
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(self.btn_repair)
        row.addWidget(self.btn_switch)
        root.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.lbl_step = QLabel("")
        root.addWidget(self.progress)
        root.addWidget(self.lbl_step)

        self.lbl_status = QLabel()
        root.addWidget(self.lbl_status)

        self.btn_add.clicked.connect(self.on_add)
        self.btn_edit.clicked.connect(self.on_edit)
        self.btn_del.clicked.connect(self.on_del)
        self.btn_switch.clicked.connect(self.on_switch)
        self.btn_repair.clicked.connect(self.on_repair)
        self.btn_nics.clicked.connect(self.show_nics)
        self.cb_lang.currentIndexChanged.connect(self.on_lang)

    def retranslate(self):
        self.setWindowTitle(tr(self.lang, "title"))
        self.lbl_lang.setText(tr(self.lang, "lang"))
        self.table.setHorizontalHeaderLabels([
            tr(self.lang, "col_name"), tr(self.lang, "col_ip"),
            tr(self.lang, "col_gw"), tr(self.lang, "col_nic"),
            tr(self.lang, "col_dns"), tr(self.lang, "col_state")])
        self.btn_add.setText(tr(self.lang, "btn_add"))
        self.btn_edit.setText(tr(self.lang, "btn_edit"))
        self.btn_del.setText(tr(self.lang, "btn_del"))
        self.btn_repair.setText(tr(self.lang, "btn_repair"))
        self.btn_nics.setText(tr(self.lang, "btn_nics"))
        self.btn_switch.setText(tr(self.lang, "btn_switch"))
        self.lbl_hint.setText(tr(self.lang, "hint"))
        if self.temp_profiles:
            self.lbl_temp.setText(tr(self.lang, "temp_hint"))
        if not self.busy:
            self.lbl_status.setText(tr(self.lang, "status_ready"))
            self.lbl_step.setText("")
        if self.nics:
            self.lbl_scan.setText(tr(self.lang, "scan_label", n=len(self.nics)))
        else:
            self.lbl_scan.setText(tr(self.lang, "scanning"))
        self.refresh_table()

    def all_rows(self):
        return self.cfg["profiles"] + self.temp_profiles

    def refresh_table(self):
        self.table.setRowCount(0)
        for i, p in enumerate(self.all_rows()):
            is_temp = bool(p.get("_temp"))
            self.table.insertRow(i)
            nic = p.get("nic", "")
            st = self.states.get(nic, "")
            if is_temp:
                ip_text = p.get("ip") or "-"
                gw_text = p.get("gw") or "-"
                state_text = tr(self.lang, "temp_tag")
                dns_list = p.get("dns_list") or []
            else:
                ip_text = tr(self.lang, "cfg_dhcp_name") if p.get("type") == "dhcp" else p.get("ip", "")
                gw_text = "-" if p.get("type") == "dhcp" else p.get("gw", "")
                key = "state_up" if st == "up" else ("state_down" if st == "down" else "state_unknown")
                state_text = tr(self.lang, key)
                dns_list = [x for x in (p.get("dns1", ""), p.get("dns2", "")) if x]
            dns_text = ", ".join(dns_list) or "-"
            for j, val in enumerate((p.get("name", ""), ip_text, gw_text,
                                     nic, dns_text, state_text)):
                it = QTableWidgetItem(val)
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if is_temp:
                    it.setBackground(QColor(Qt.GlobalColor.lightGray))
                if j == 5 and not is_temp:
                    it.setForeground(QColor(Qt.GlobalColor.darkGreen if st == "up"
                                            else Qt.GlobalColor.darkRed if st == "down"
                                            else Qt.GlobalColor.gray))
                self.table.setItem(i, j, it)
        if self.table.rowCount() > 0 and self.table.currentRow() < 0:
            self.table.selectRow(0)

    def selected(self):
        r = self.table.currentRow()
        rows = self.all_rows()
        if r < 0 or r >= len(rows):
            QMessageBox.information(self, tr(self.lang, "warn_title"), tr(self.lang, "warn_select"))
            return None, -1, False
        return rows[r], r, r >= len(self.cfg["profiles"])

    def set_busy(self, busy):
        self.busy = busy
        for b in (self.btn_add, self.btn_edit, self.btn_del,
                  self.btn_repair, self.btn_switch, self.btn_nics, self.cb_lang):
            b.setEnabled(not busy)
        self.table.setEnabled(not busy)

    def on_lang(self, idx):
        if 0 <= idx < len(LANGS):
            self.lang = LANGS[idx]
            self.cfg["language"] = self.lang
            save_cfg(self.cfg)
            self.retranslate()

    def on_add(self):
        dlg = ProfileDialog(self, self.lang, self.nics, None,
                            [x.get("name") for x in self.cfg["profiles"]])
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            self.cfg["profiles"].append(dlg.result_data)
            save_cfg(self.cfg)
            self.refresh_table()
            self.table.selectRow(len(self.cfg["profiles"]) - 1)

    def on_edit(self):
        p, idx, is_temp = self.selected()
        if p is None:
            return
        if is_temp:
            QMessageBox.information(self, tr(self.lang, "warn_title"), tr(self.lang, "temp_readonly"))
            return
        others = [x.get("name") for i, x in enumerate(self.cfg["profiles"]) if i != idx]
        dlg = ProfileDialog(self, self.lang, self.nics, p, others)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            self.cfg["profiles"][idx] = dlg.result_data
            save_cfg(self.cfg)
            self.refresh_table()
            self.table.selectRow(idx)

    def on_del(self):
        p, idx, is_temp = self.selected()
        if p is None:
            return
        if QMessageBox.question(self, tr(self.lang, "del_title"),
                                tr(self.lang, "del_msg", name=p.get("name", "")),
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        if is_temp:
            self.temp_profiles.pop(idx - len(self.cfg["profiles"]))
        else:
            self.cfg["profiles"].pop(idx)
            save_cfg(self.cfg)
        if not self.temp_profiles:
            self.lbl_temp.setText("")
        self.refresh_table()

    def scan_nics(self):
        """启动时（及切换后）重新扫描本机网卡，结果只用于显示和下拉选择"""
        self.nics = list_nics()
        self.states = nic_states()
        self.lbl_scan.setText(tr(self.lang, "scan_label", n=len(self.nics)))
        self.refresh_table()

    def show_nics(self):
        snap = snapshot_all()
        names, details = [], []
        for i, n in enumerate(self.nics, 1):
            st = self.states.get(n, "")
            key = "state_up" if st == "up" else ("state_down" if st == "down" else "state_unknown")
            state = tr(self.lang, key)
            d = snap.get(n, {})
            ip = d.get("ip") or "-"
            gw = d.get("gw") or "-"
            dns = ", ".join(d.get("dns") or []) or "-"
            typ = "DHCP" if d.get("type") == "dhcp" else "STATIC"
            names.append("%d. %s  [%s]" % (i, n, state))
            details.append("%d. %s  [%s]  %s\n     IP: %s | GW: %s | DNS: %s" %
                           (i, n, state, typ, ip, gw, dns))
        box = QMessageBox(self)
        box.setWindowTitle(tr(self.lang, "btn_nics"))
        box.setText(tr(self.lang, "scan_label", n=len(self.nics)) + "\n\n" + "\n".join(names))
        box.setDetailedText("\n".join(details) or "-")
        box.exec()

    def make_temp_profile(self, pre, nic):
        """切换前配置 -> 内存临时条目，绝不写入 config.json"""
        dns = pre.get("dns") or []
        mode = "dhcp" if pre.get("type") == "dhcp" else ("static" if dns else "none")
        return {
            "name": "[临时] 切换前 · %s · %s" % (nic, time.strftime("%H:%M:%S")),
            "type": pre.get("type", "dhcp"), "nic": nic,
            "ip": pre.get("ip", ""), "mask": pre.get("mask", "255.255.255.0"),
            "gw": pre.get("gw", ""),
            "dns1": dns[0] if dns else "", "dns2": dns[1] if len(dns) > 1 else "",
            "dns_list": list(dns), "dns_mode": mode,
            "_temp": True,
        }

    def on_repair(self):
        """只把选中配置对应的那一块网卡恢复 DHCP"""
        if self.busy:
            return
        p, _, _ = self.selected()
        nic = (p.get("nic") if p else None) or "以太网"
        if QMessageBox.question(
                self, tr(self.lang, "repair_title"),
                tr(self.lang, "repair_msg", nic=nic),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self.lbl_temp.setText("")
        self.set_busy(True)
        self.progress.setValue(0)
        self.lbl_status.setText(tr(self.lang, "status_switching"))
        self.worker = RepairWorker(nic, self.lang)
        self.worker.progressed.connect(self.on_progress)
        self.worker.succeeded.connect(self.on_repair_done)
        self.worker.failed.connect(lambda s, e: self.on_fail(s, e, ""))
        self.worker.start()

    def on_repair_done(self, detail):
        self.set_busy(False)
        self.lbl_status.setText(tr(self.lang, "status_ready"))
        self.scan_nics()
        QMessageBox.information(self, tr(self.lang, "repair_title"),
                                tr(self.lang, "repair_done", detail=detail))

    def on_switch(self):
        if self.busy:
            return
        p, _, is_temp = self.selected()
        if p is None:
            return
        nic = p.get("nic") or "以太网"

        self.states = nic_states()
        if self.states.get(nic) == "down":
            if QMessageBox.question(
                    self, tr(self.lang, "warn_title"),
                    tr(self.lang, "warn_disconnected", nic=nic),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes) != QMessageBox.StandardButton.Yes:
                return
        self.active = active_nic()
        if self.active and self.active != nic:
            if QMessageBox.question(
                    self, tr(self.lang, "confirm_title"),
                    tr(self.lang, "warn_active_nic", active=self.active, nic=nic),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return

        if is_temp:
            dns_txt = ", ".join(p.get("dns_list") or []) or "-"
            if QMessageBox.question(
                    self, tr(self.lang, "restore_title"),
                    tr(self.lang, "restore_msg", nic=nic, ip=p.get("ip") or "-",
                       gw=p.get("gw") or "-", dns=dns_txt),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            self.launch_switch(p)
            return

        dhcp = p.get("type") == "dhcp"
        ip_txt = tr(self.lang, "cfg_dhcp_name") if dhcp else p.get("ip", "")
        if QMessageBox.question(
                self, tr(self.lang, "confirm_title"),
                tr(self.lang, "confirm_msg", name=p.get("name", ""), ip=ip_txt,
                   gw=("-" if dhcp else p.get("gw", "")), nic=nic),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return

        # 临时记录：只在内存里，关闭程序即消失，绝不写入 config.json
        pre = capture_nic(nic)
        self.temp_profiles.append(self.make_temp_profile(pre, nic))
        self.refresh_table()
        self.lbl_temp.setText(tr(self.lang, "temp_hint"))
        self.launch_switch(p)

    def launch_switch(self, p):
        self.set_busy(True)
        self.progress.setValue(0)
        self.lbl_status.setText(tr(self.lang, "status_switching"))
        self.worker = SwitchWorker(p, self.lang)
        self.worker.progressed.connect(self.on_progress)
        self.worker.succeeded.connect(self.on_success)
        self.worker.failed.connect(self.on_fail)
        self.worker.start()

    def on_progress(self, value, text):
        self.progress.setValue(value)
        self.lbl_step.setText(text)

    def on_success(self, ip_label, gw_label, detail):
        self.set_busy(False)
        self.lbl_status.setText(tr(self.lang, "status_ok", ip=ip_label))
        self.scan_nics()
        if self.temp_profiles:
            detail += "\n\n" + tr(self.lang, "temp_hint")
        QMessageBox.information(self, tr(self.lang, "done_title"),
                                tr(self.lang, "done_msg", ip=ip_label, gw=gw_label, detail=detail))

    def on_fail(self, step, err, backup):
        self.set_busy(False)
        self.lbl_status.setText(tr(self.lang, "status_fail"))
        QMessageBox.critical(self, tr(self.lang, "fail_title"),
                             tr(self.lang, "fail_msg", step=step, error=err))

def main():
    smoke = "--smoke" in sys.argv
    if "--no-elevate" not in sys.argv and not is_admin():
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, "", str(APP_DIR), 1)
        if int(rc) > 32:
            sys.exit(0)
        a = QApplication(sys.argv)
        QMessageBox.warning(None, TR["zh-CN"]["warn_title"], TR["zh-CN"]["warn_admin"])
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(QSS)
    w = MainWindow()
    w.show()
    if smoke:
        out = Path(os.environ.get("TEMP", ".")) / "ipswitcher_smoke.txt"

        def finish():
            try:
                out.write_text("OK langs=%d profiles=%d nics=%d temp=%d" %
                               (len(LANGS), len(w.cfg["profiles"]), len(w.nics), len(w.temp_profiles)),
                               encoding="utf-8")
            except Exception:
                pass
            app.quit()

        QTimer.singleShot(1500, finish)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
