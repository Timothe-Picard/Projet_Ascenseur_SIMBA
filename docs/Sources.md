# Sources

1. M. Makar, L. Pravica et M. Kutija, « Supercapacitor-Based Energy Storage in Elevators to Improve Energy Efficiency of Buildings », Applied Sciences, vol. 12, no 14, art. 7184, 2022. [Article scientifique](https://doi.org/10.3390/app12147184). Architecture de récupération, choix de l'association de cellules et plage de tension. Le modèle de ce projet utilise un DC/DC monophasé, contrairement au convertisseur six phases de l'article.
2. SIMBA, [SIMBA Python Library — guide d'installation et d'activation](https://doc.simba.io/python_api/overview/). API, environnement de simulation.
3. SIMBA, [Circuit — documentation de l'API](https://doc.simba.io/python_api/generated_doc/Simba.Data.Circuit/). Ajout de composants, connexions, exploration des broches.
4. SIMBA, [Python Library — exemple de création et de simulation](https://simba.io/product/python_library). Exemple de lancement transient et extraction des résultats.
5. Microchip Technology, [AN1078 — Sensorless Field Oriented Control of PMSM Motors](https://ww1.microchip.com/downloads/en/AppNotes/01078A.pdf), 2007. Transformations de coordonnées et boucles PI. Le modèle étudié ici utilise l'angle rotorique directement disponible dans SIMBA, non un observateur sensorless.
6. Texas Instruments, [TIDM-BUCKBOOST-BIDIR — Bi-Directional Non-Isolated Buck Boost Converter](https://www.ti.com/tool/TIDM-BUCKBOOST-BIDIR). Principe du convertisseur non isolé bidirectionnel ; les paramètres et rendements de cette référence ne sont pas ceux du projet.
7. Eaton, [Supercapacitor modules application guidelines](https://www.eaton.com/content/dam/eaton/products/electronic-components/resources/technical/eaton-supercapacitor-modules-application-guidelines.pdf). Capacité, ESR, limitation du courant et fonctionnement des modules.

Les résultats numériques sont ceux des simulations et calculs de ce projet, et non des données des fabricants. Les sources web ont été consultées le 1er janvier 2027.
