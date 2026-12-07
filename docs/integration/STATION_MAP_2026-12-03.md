# Portal-style station map, 3 Dec 2026

New files (copy into K:\airlume, nothing existing is overwritten):
- airlume\viz\station_map.py
- tests\test_station_map_2026_12_03.py
- tests\fixtures\epa_all_stations_2026-12-03.json  (74 stations read from the portal page, 3 Dec 06:50 PKT)

## Wire in (REFERENCE ONLY, edit streamlit_app.py by hand)
    from airlume.viz import station_map as sm
    frame = sm.prepare(latest_df, now_utc, palette="portal", selected=selected_station_id)
    st.pydeck_chart(sm.deck(frame, wind=True), height=560)
    # legend: sm.legend_items() gives label, range, hex, text colour for st.html chips

latest_df columns: station_id, name, city, lat, lon, ts (UTC), aqi, pm25, pm10, co, so2, no2, o3, wind_speed, wind_direction.
Stations from data/registry/stations_network.csv that are missing from the page: add them with only station_id, name, city, lat, lon and they are drawn as hollow grey "not reporting".

## Decisions for the team
1. Palette: default is the portal's published colours (palette="portal"). palette="project" keeps the soft set. aqi.py is unchanged, so test_ui still passes. Choose one and record it in docs.
2. Basemap: CARTO Positron (keyless). Not verified from the sandbox, which blocks tile hosts. Check once on K: if the map is blank, set CARTO_API_KEY in .env.
3. Honesty rules kept: 500 shows as "500+", missing pollutant is a dash, not-reporting has no value, wind arrows are measured only, halo is a visibility aid.

## Found 3 Dec
The portal dropped Attock, Khushab, Kot Addu and Mianwali from its page and added DD Development Bahawalnagar (id 209). Registry needs one new row and reconcile() will flag the four as absent.

## Not verified
Real deck.gl render (sandbox cannot load deck.gl CDN). Layout was checked with an SVG drawing of the same frame. Run the app and look.

## Forecast line chart (design spec section F)
New: airlume\viz\forecast_chart.py, tests\test_forecast_chart_2026_12_03.py (9 tests).
    from airlume.viz.forecast_chart import forecast_chart
    st.altair_chart(forecast_chart(observed, forecast, yesterday, mae=mae_30d), use_container_width=True)
observed: t (tz-aware), aqi. forecast: t, aqi. yesterday: t shifted to today's clock, aqi. mae from the app's own past scoring, never a made-up number.
Beyond the portal: band stripes carry the scale and the axis fits the data (snapped to band edges, always from 0), dashed forecast from "now" with a +/- MAE band, ghost line for yesterday, markers only at max, min and now, gaps for missing hours (grey ticks on the baseline), direct labels, no legend, no area fill.
Known: Observed label can touch the Now marker. Checked in vl-convert only, not in Streamlit. The spec's extras (hover crosshair, phone layout, day labels at midnight, full-scale toggle UI) are not built yet.
Design spec: /home/claude/work/design/DESIGN_SPEC.md (also saved to the Project as file 26).
