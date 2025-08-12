# RRHH + QBO API (FastAPI)

Listo para desplegar en Render Free con `render.yaml`.

## Pasos rápidos
1) Crea app en Intuit Developer y consigue CLIENT_ID/SECRET.
2) Conecta repo en Render (Blueprint) y deja que cree Web + Postgres.
3) Completa variables en Render: INTUIT_CLIENT_ID / INTUIT_CLIENT_SECRET / (después) QBO_REALM_ID.
4) Visita `/auth/connect` para autorizar, copia `realmId` y colócalo en QBO_REALM_ID.
5) Corre `POST /account-mapping/seed`, completa cuentas con `PATCH`, y cierra nómina con `POST /payroll/close-period-cr`.
