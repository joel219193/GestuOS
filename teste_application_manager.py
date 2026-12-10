from gui.application_manager import ApplicationManager


manager = ApplicationManager()


manager.log_event.connect(
    print
)

manager.application_selected.connect(
    lambda app: print(f"\nAplicação ativa: {app}")
)

manager.status_changed.connect(
    lambda name, value: print(f"{name}: {value}")
)


print("Aplicações disponíveis:")
print(manager.get_supported_applications())


print("\nSolicitando seleção...")
manager.request_selection()


print("\nSelecionando Word...")
manager.select_application("word")


print("\nAplicação atual:")
print(manager.get_current_application())