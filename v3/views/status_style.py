def status_style(status):
    return {'realise':('✔','Réalisé','success'),'planifie':('○','Planifié','info'),'annule':('⊘','Annulé','muted'),'interrompu':('✖','Interrompu','danger'),'disponible':('✔','Disponible','success'),'en_service':('▶','En service','info'),'maintenance':('⚠','Maintenance','warning'),'indisponible':('✖','Indisponible','danger')}.get(status,('•',status,'muted'))
