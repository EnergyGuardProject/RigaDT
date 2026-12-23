# EnergyGuard Riga's Buildings Digital Twin

Riga's Buildings Digital Twin combines multiple data sources into a geospatially enriched visualization of the city's residential building stock, presented through an interactive map interface. Each building is enriched with EPC information, structural and audit data, and continuously updated heating consumption records. City-level historical and real-time meteorological data add further context, since weather is closely tied to energy efficiency.

Users can explore, filter and analyze building performance within the urban context. Beyond visual exploration, export options and API access to the underlying datasets let solution providers integrate building data into their applications, analytics pipelines and decision support tools, supporting AI experimentation and validation in the building sector.


---

## Repository structure

```
Riga-Digital-Twin-/
├── index.html              # Code implementation of the digital twin:
├── app.js                  #   page layout, application logic (data loading,
├── styles.css              #   rendering, filters, popups, charts) and styles
├── data/                   # Datasets used by the digital twin
├── data_preprocessing/     # Pipeline that builds and updates the datasets
└── riga-data-lake-api/     # API serving the datasets to the EnergyGuard data lake
```

## Keeping the data up to date

The data is updated automatically once a month. `data_preprocessing/run_pipeline.py`
downloads the current data from data.gov.lv and GeoRiga, rebuilds the building
dataset, and appends the new months to the history already in
`data/DT_data_enriched.json`, the air quality files and the weather files. If a
check fails, nothing is published. Each published GeoJSON is also kept with its
timestamp in `data_preprocessing/output/geojson_backup/`, and the latest is stored in
the dashboard's PostgreSQL database.

See [data_preprocessing/README.md](data_preprocessing/README.md) for how to run
it, and [data_preprocessing/docs/](data_preprocessing/docs/README.md) for each step.

## API

`riga-data-lake-api/` is a FastAPI service that requires a Keycloak login. It
serves the GIS and cadastre datasets, and the Digital Twin dataset itself:
buildings (`/dt/buildings`), air quality (`/dt/air-quality`) and weather
(`/dt/weather`), read from `data/`. Updated files are served without a restart.
See [riga-data-lake-api/README.md](riga-data-lake-api/README.md) for endpoints
and deployment.
