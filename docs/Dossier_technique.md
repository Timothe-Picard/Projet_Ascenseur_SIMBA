# Dossier technique détaillé

Les étapes ci-dessous retracent les essais du modèle numérique. Le rapport académique synthétique est un document distinct. Les figures proviennent des exports analysés du projet ; les schémas de principe sont des vues documentaires.

# Introduction

Lors du déplacement d’un ascenseur, le moteur peut fonctionner en mode moteur ou en mode générateur selon le sens de déplacement, la charge de la cabine et la phase du mouvement. En mode générateur, l’énergie mécanique est convertie en énergie électrique. Lorsque le réseau est raccordé au variateur par un redresseur à diodes, l’énergie ne peut pas être directement renvoyée vers le réseau par ce redresseur. Elle est alors disponible sur le bus continu et peut provoquer une augmentation de sa tension.

L’objectif du projet est de développer sous SIMBA un variateur de vitesse pour une machine synchrone à aimants permanents (PMSM) et d’étudier l’intégration d’un stockage par supercondensateurs. Le principe d’un stockage associé à un convertisseur DC/DC bidirectionnel est notamment étudié par Makar, Pravica et Kutija ([article de référence](https://doi.org/10.3390/app12147184)). La conception est conduite progressivement : alimentation, conversion de puissance, commande du moteur, mouvement mécanique, freinage puis stockage d’énergie.

# Architecture du système

Le dispositif associe une chaîne de puissance et une chaîne de commande. Les chemins d’énergie sont distincts des signaux de mesure et de commande : le réseau peut alimenter le bus par le pont de diodes, tandis que le moteur et le stockage peuvent échanger de l’énergie dans les deux sens avec le bus. Le frein résistif constitue un chemin dissipatif de secours.

![Architecture fonctionnelle du montage final. Les repères SC01 à SC06 désignent les familles de commande et de mesure détaillées dans ce rapport, sans modification du design SIMBA. ](figures/16A_Architecture_Fonctionnelle.png)

*Architecture fonctionnelle du montage final. Les repères SC01 à SC06 désignent les familles de commande et de mesure détaillées dans ce rapport, sans modification du design SIMBA.*

L’onduleur applique les tensions triphasées à la PMSM. La position et la vitesse demandées sont converties en références de courant par SC01 ; SC02 réalise la commande vectorielle ; SC03 produit les impulsions PWM des six IGBT. SC04 commande la résistance de freinage par hystérésis, SC05 gère la branche de stockage et SC06 mesure les puissances et intègre les énergies sans intervenir dans les boucles de commande.

Les schémas de principe ci-après sont redessinés d’après les connexions du modèle 15D1. Les interrupteurs idéaux commandés sont représentés par un contact de principe, avec leurs diodes antiparallèles lorsqu’elles existent. Les bornes de même repère désignent le même nœud électrique ; les mesures et les liaisons de commande sont décrites séparément pour conserver la lisibilité. La disposition native complète est donnée en annexe (figure correspondante). L’inventaire de la section correspondante précise les fonctions et paramètres des 173 composants.

# Alimentation et bus continu

![Liaisons de puissance du réseau triphasé, du pont PD3 et de la précharge. U, V, W relient les trois circuits de phase aux milieux des trois branches du pont. ](figures/16A_Puissance_Reseau_Bus.png)

*Liaisons de puissance du réseau triphasé, du pont PD3 et de la précharge. U, V, W relient les trois circuits de phase aux milieux des trois branches du pont.*

## Redresseur triphasé à diodes

Le pont PD3 comporte six diodes. À chaque instant, la phase de tension la plus élevée peut alimenter la borne positive et la phase de tension la plus faible la borne négative. Cette conduction dépend également de la tension du condensateur et du courant demandé par l’onduleur.

Pour une alimentation triphasée équilibrée de tension composée efficace $U_{LL}=400\,\mathrm{V}$ et de fréquence $f=50\,\mathrm{Hz}$ : $$U_{ph}=\frac{U_{LL}}{\sqrt{3}}=230.94\,\mathrm{V},\qquad
U_{DC,\text{crête}}=\sqrt{2}\,U_{LL}=565.69\,\mathrm{V}.$$ La moyenne théorique du pont idéal en conduction continue vaut $$U_{DC,\text{moy}}=\frac{3\sqrt{2}}{\pi}U_{LL}=540.19\,\mathrm{V}.$$ Il ne faut pas confondre cette moyenne avec la tension à vide d’un bus filtré par condensateur, proche de la valeur de crête. Les six alternances redressées conduisent à une fréquence fondamentale d’ondulation de $6f=300\,\mathrm{Hz}$.

## Condensateur et précharge

Le condensateur $C_{DC}=4700\,\mu\mathrm{F}$ limite les variations de tension en stockant temporairement l’énergie entre le réseau et l’onduleur. Son énergie est donnée par $E_C=\tfrac12 C_{DC} U_{DC}^2$, soit approximativement 752 J à la tension de crête du réseau. Sans limitation, la charge initiale d’un condensateur déchargé peut produire un courant d’appel élevé.

Une résistance de précharge $R=68\,\Omega$ est donc placée en série au démarrage puis contournée par un interrupteur commandé $K_1$ à $t=4\,\mathrm{s}$. Dans une approximation RC alimentée par une tension continue équivalente : $$I(0)\simeq\frac{565,69}{68}=8.32\,\mathrm{A},
\qquad \tau=RC=0.3196\,\mathrm{s}.$$ Ces relations donnent des ordres de grandeur ; la charge effective dépend de la conduction du redresseur. L’activation de la PWM est différée jusqu’à la fin de la précharge pour éviter de commander le moteur pendant l’établissement du bus.

# Onduleur triphasé

L’onduleur comprend trois bras, chacun constitué d’un interrupteur haut et d’un interrupteur bas, avec diodes antiparallèles. Les IGBT commandent les connexions des phases du moteur aux deux potentiels du bus. Les diodes offrent un chemin au courant inductif lorsque les interrupteurs ne sont pas commandés et permettent les échanges d’énergie avec le bus.

![Schéma de puissance de l’onduleur triphasé et de la branche dissipative. Les six IGBT idéaux sont représentés par des interrupteurs commandés T_H/T_B ; les indices U, V et W identifient chaque bras. Les diodes sont antiparallèles. ](figures/16A_Puissance_Onduleur_Frein.png)

*Schéma de puissance de l’onduleur triphasé et de la branche dissipative. Les six IGBT idéaux sont représentés par des interrupteurs commandés T_H/T_B ; les indices U, V et W identifient chaque bras. Les diodes sont antiparallèles.*

## Modulation et temps mort

La PWM compare les modulantes à une porteuse triangulaire de fréquence 10 kHz. La période de commutation vaut $T_{PWM}=100\,\mu\mathrm{s}$. La commande de chacun des deux interrupteurs d’un bras est complémentaire avant insertion du temps mort. Les deux commandes ne doivent pas être actives simultanément, ce qui risquerait de court-circuiter les bornes du bus.

Le temps mort choisi est $t_m=2\,\mu\mathrm{s}$. Dans le modèle, le front montant est retardé de cette durée tandis que le front descendant n’est pas retardé. Avec deux commutations par période, la fraction théorique sans commande active vaut $2t_m/T_{PWM}=4\%$. Le temps mort modifie aussi la tension moyenne réellement appliquée à la phase, ce qui motive une compensation dans la commande.

![SC03 : comparaison de la modulante à la porteuse, inversion, autorisation et temps morts sur le bras U. La structure est répétée pour V et W. ](figures/16A_SC03_PWM_Temps_Morts.png)

*SC03 : comparaison de la modulante à la porteuse, inversion, autorisation et temps morts sur le bras U. La structure est répétée pour V et W.*

Pour une porteuse triangulaire symétrique et une modulante normalisée $m\in[-1,1]$ supposée constante pendant une période, le rapport cyclique théorique du transistor haut vaut $D=(m+1)/2$. La tension moyenne du point milieu par rapport au rail négatif vaut $DU_{DC}$, ou $mU_{DC}/2$ par rapport au milieu du bus. Cette relation justifie le gain de l’onduleur retenu dans le calcul des PI de courant. Les temps morts, les saturations et les variations de tension du bus empêchent d’appliquer exactement ce modèle moyenné en toutes circonstances.

## Validation numérique des commutations

L’essai 10D3D3C2B utilise un pas fixe de 500 ns et une fenêtre d’enregistrement de 20 ms en fin de simulation. Le temps mort représente quatre pas du solveur. Sur 200 périodes de porteuse, les 400 transitions analysées présentent un temps mort de 2 μs. Aucun chevauchement n’a été détecté aux points enregistrés pour le bras U. Cette observation ne constitue pas une caractérisation des retards physiques des IGBT ni une validation des trois bras sur tous les régimes.

![Porteuse, commandes complémentaires et temps mort du bras U. Courbes extraites du CSV SIMBA 10D3D3C2B. ](figures/10D3D3C2B_Commutations_Bras_U.png)

*Porteuse, commandes complémentaires et temps mort du bras U. Courbes extraites du CSV SIMBA 10D3D3C2B.*

# Machine synchrone et commande vectorielle

## Modèle du moteur

Le PMSM crée son couple grâce à l’interaction entre le champ rotorique des aimants permanents et les courants statoriques. La commande vectorielle transforme les courants triphasés dans un repère tournant $dq$, de façon à réguler séparément les composantes directe et en quadrature. Dans le modèle à quatre paires de pôles ($p=4$), $\omega_e=p\omega_m$.

Les équations usuelles du modèle PMSM sont $$v_d=R_s i_d+L_d\frac{di_d}{dt}-\omega_e L_q i_q,\qquad
v_q=R_s i_q+L_q\frac{di_q}{dt}+\omega_e(L_d i_d+\psi_f).$$ Le couple électromagnétique est généralement exprimé sous la forme $$T_e=\frac{3}{2}p\left[\psi_f i_q+(L_d-L_q)i_di_q\right].$$ Ces expressions supposent la convention de transformation de Park correspondante. Dans les essais du projet, la relation simplifiée retenue pour $i_d\simeq0$ est $T_e\simeq K_t i_q$ avec $K_t=13.2583\,\mathrm{N.m/A}$. Les paramètres de la machine constituent des hypothèses du modèle et non une caractérisation constructeur complète.

Dans la convention de Park à amplitude conservée, une écriture usuelle des composantes directes et en quadrature est $$\begin{aligned}
i_d&=\frac23\left[i_a\cos\theta_e+i_b\cos(\theta_e-2\pi/3)
+i_c\cos(\theta_e+2\pi/3)\right],\\
i_q&=-\frac23\left[i_a\sin\theta_e+i_b\sin(\theta_e-2\pi/3)
+i_c\sin(\theta_e+2\pi/3)\right],\\
i_0&=\frac13(i_a+i_b+i_c).
\end{aligned}$$ Ce changement de repère fait apparaître des grandeurs presque continues en régime permanent, et permet d’utiliser des correcteurs PI. Le signe et l’échelle de la transformation doivent être cohérents avec ceux des blocs SIMBA, du modèle moteur et de la transformation inverse. La composante inverse de tension triphasée, par exemple pour la phase A, s’écrit dans la même convention $v_a^*=v_d^*\cos\theta_e-v_q^*\sin\theta_e+v_0^*$. Dans le montage, l’angle est fourni directement par la PMSM et $v_0^*=0$.

Les flux et les courants déterminent le couple et, par conséquent, l’énergie mécanique échangée. Le signe de $P_m=T_e\omega_m$ distingue un entraînement moteur ($P_m>0$) d’un fonctionnement générateur ($P_m<0$), indépendamment du signe de la vitesse seule. Ce critère explique que le trajet inverse de l’ascenseur puisse consommer l’énergie stockée pendant le trajet générateur.

## Boucles de courant

Les sondes de courant mesurent les trois phases. La transformation de Park utilise l’angle électrique du rotor pour produire $i_d$ et $i_q$. Le courant $i_d$ est asservi à zéro dans les conditions étudiées ; $i_q$ suit la consigne de couple. Le régulateur PI applique une correction proportionnelle à l’erreur et une correction intégrale afin de réduire l’erreur permanente.

Pour le modèle électrique découplé $1/(Ls+R_s)$, la bande passante théorique retenue est $f_c=300\,\mathrm{Hz}$. Avec un gain normalisé de l’onduleur supposé égal à $G=282.5\,\mathrm{V}$ : $$K_p=\frac{L\,2\pi f_c}{G},
\qquad
K_i=\frac{R_s\,2\pi f_c}{G}.$$ Les valeurs nominales $L_d=50\,\mathrm{mH}$, $L_q=5\,\mathrm{mH}$ et $R_s=0,67\,\Omega$ conduisent à $K_{p,d}=0,33362$, $K_{p,q}=0,033362$ et $K_i=4,47051$. Les deux PI sont échantillonnés à 100 μs ; leurs sorties normalisées sont limitées à $\pm0,35$.

La compensation de force contre-électromotrice réduit l’effort demandé au PI quadrature lorsque la vitesse augmente. Le découplage des axes prend en compte les termes croisés dépendant de $\omega_e$, $i_d$ et $i_q$. Une transformation de Park inverse reconstruit les références triphasées destinées à la PWM. L’ensemble constitue une chaîne de régulation et non une source de tension imposée indépendamment du mouvement.

## Chaîne de calcul des tensions triphasées

Les deux sorties PI ne sont pas directement appliquées aux interrupteurs. La chaîne comporte deux corrections physiques, puis une reconstruction des signaux triphasés. Dans le modèle normalisé, le terme de force contre-électromotrice est proportionnel à la vitesse mesurée $N$ en tr/min. Le bloc `COMPENSATION_FCEM` applique au régulateur quadrature la correction $0,00327646N$, suivie d’une saturation à $\pm0,35$. À 50 tr/min, ce terme vaut environ $0,1638$. Il anticipe la tension nécessaire pour compenser la tension induite par les aimants.

Le dimensionnement des coefficients de découplage est obtenu en ramenant les tensions physiques à une modulante normalisée par le gain $G=282,5$ V et en utilisant $\omega_e=4(2\pi/60)N$ : $$\begin{aligned}
a_d&=\frac{4(2\pi/60)L_q}{G}=7,41379\times10^{-6},\\
a_q&=\frac{4(2\pi/60)L_d}{G}=7,41379\times10^{-5}.
\end{aligned}$$ Ainsi les opérations réalisées sur les sorties PI sont respectivement $-a_dNi_q$ et $+a_qNi_d$. Les valeurs des coefficients programmés sont celles du modèle final ; elles correspondent à l’hypothèse d’inductances nominales et de gain d’onduleur constant. Lorsque les courants ou la tension du bus s’écartent des conditions de dimensionnement, ces compensations restent approximatives.

Les blocs `DECOUPLAGE_D` et `DECOUPLAGE_Q` compensent respectivement les termes $-\omega_e L_q i_q$ et $+\omega_e L_d i_d$. Les coefficients sont calculés dans la convention normalisée de la commande. La transformation inverse `PARK_DQ_ABC` convertit les deux consignes corrigées en trois modulantes avec une composante homopolaire nulle.

Une seconde transformation inverse, `PARK_IREF_ABC`, transforme les références de courant dans le repère des phases. Elle fournit au correcteur de temps mort le signe attendu du courant pour chaque phase. Pour une phase $k$, la correction programmée est $$m_k^*=\operatorname{sat}_{\pm0,95}
\left(m_k+0,04\operatorname{sat}_{\pm1}
\left(\frac{i_{k,ref}}{0,5\,\mathrm A}\right)\right).$$ La transition progressive autour de zéro évite une correction discontinue lorsque le courant de référence change de signe. La limite $\pm0,95$ conserve une marge par rapport à la porteuse de plage $[-1,1]$. Cette compensation est une approximation du comportement de commutation du modèle, non une mesure de la chute de tension réelle des composants.

Les comparateurs créent les commandes hautes, les inverseurs logiques créent les commandes basses et les produits d’autorisation neutralisent les six commandes avant $t=4.15\,\mathrm{s}$. Les six blocs de temps mort sont placés après cette autorisation pour retarder les fronts montants. Le signal d’autorisation bloque également les erreurs transmises aux PI de courant et la consigne quadrature avant le démarrage.

![SC02 : régulations de courant, compensation FCEM et couplages, transformations inverses et compensation des temps morts. Les signaux de vitesse et les courants de retour participent aussi aux termes anticipés. ](figures/16A_SC02_Commande_FOC.png)

*SC02 : régulations de courant, compensation FCEM et couplages, transformations inverses et compensation des temps morts. Les signaux de vitesse et les courants de retour participent aussi aux termes anticipés.*

# Modèle mécanique et commande de position

Avec une suspension 2:1, le déplacement de la cabine est relié à la vitesse angulaire du moteur par un rayon équivalent $r_e=0.1243398\,\mathrm{m}$ : $$v=r_e\omega_m=\frac{r_e2\pi}{60}N=\frac{N}{76,8}.$$ La cabine de 800 kg, la charge d’essai de 275 kg et le contrepoids de 1115 kg conduisent à un déséquilibre de −40 kg. Dans le sens montant positif, le couple externe est $$T_{ext}=-(m_{cab}+m_{charge}-m_{cp})gr_e
=48.79094\,\mathrm{N.m}.$$ L’inertie ramenée est $J=J_r+(m_{cab}+m_{charge}+m_{cp})r_e^2=34.16824\,\mathrm{kg\,m^2}$ pour $J_r=0.31\,\mathrm{kg\,m^2}$. Le modèle mécanique idéal néglige les frottements et la souplesse des câbles.

## Trajectoire et compensation

La consigne de vitesse passe de zéro à 50 tr/min en 5 s, reste constante pendant 3 s, puis redescend à zéro en 7 s. Le déplacement théorique est $$x_{ref,max}=\frac{50}{76,8}\left(\frac52+3+\frac72\right)
=5.859375\,\mathrm{m}.$$ La référence de courant quadrature combine l’action PI de vitesse, la compensation gravitationnelle et la compensation de l’inertie : $$i_{q,ref}=\operatorname{sat}_{\pm8\,\mathrm A}
\left(i_{q,PI}+\frac{J\dot\omega_{ref}-T_{ext}}{K_t}\right).$$ À vitesse constante, le courant de compensation vaut −3.68004 A. Pendant l’accélération, après établissement de la gravité, il vaut environ −0.98128 A, et pendant la décélération −5.60773 A. Les termes anticipés réduisent les erreurs de suivi liées au couple externe et à l’accélération.

La boucle externe de position intègre la vitesse mesurée et compare la position calculée $x$ à la trajectoire $x_{ref}$. La correction proportionnelle $\Delta N$ est limitée à $\pm2\,\mathrm{tr/min}$ : $$x(t)=\frac1{76,8}\int_0^t N(\tau)\,d\tau,
\qquad
\Delta N=\operatorname{sat}_{\pm2}\bigl(30,72(x_{ref}-x)\bigr).$$ Le gain $30,72$ en tr/min par mètre équivaut à 0.4 s<sup>−1</sup> en unités de vitesse cabine. La consigne de vitesse totale est la somme de la trajectoire et de la correction. L’intégrateur continu est utilisé au retour de position ; des blocs d’échantillonnage indépendants réduisent le volume de données enregistré sans intervenir dans la régulation.

![SC01 : consignes de trajectoire, boucle de position, boucle de vitesse et compensation gravitationnelle et inertielle. Les grandeurs de diagnostic n’agissent pas sur le pilotage. ](figures/16A_SC01_Trajectoire_Vitesse.png)

*SC01 : consignes de trajectoire, boucle de position, boucle de vitesse et compensation gravitationnelle et inertielle. Les grandeurs de diagnostic n’agissent pas sur le pilotage.*

## Régulateur de vitesse

Dans le modèle mécanique sans frottements, $J\dot\omega_m=T_e+T_{ext}$. Autour d’un régime donné, en négligeant les transitoires de la boucle interne de courant, la relation entre le courant quadrature et la vitesse exprimée en tr/min est $$G_N(s)=\frac{60K_t}{2\pi J}\frac{1}{s}=\frac{3,7054}{s}.$$ Avec le PI de vitesse $K_p=K_i=1,099044$ (gain exprimé selon l’erreur en tr/min), le dénominateur de la boucle linéarisée est $s^2+3,7054K_ps+3,7054K_i$. La pulsation naturelle est voisine de 2.02 rad/s, avec un amortissement proche de 1. Cette estimation néglige la saturation et le retard de la boucle de courant ; elle justifie l’ordre de grandeur du réglage, sans constituer un calcul complet de stabilité discrète.

Le PI de vitesse est échantillonné toutes les millisecondes et sa sortie est limitée entre $-2,39227$ et $+5,30124$ A. Il fournit la correction résiduelle en complément des termes gravitationnel et inertiel. La limitation de la consigne totale à $\pm8$ A évite une demande excessive de courant.

## Résultats de l’essai sur cycle complet

L’essai 10D3D4 couvre une simulation de 22.2 s avec un pas fixe de 500 ns et compression des données. Les positions mesurée et de référence partagent la même grille exportée. La vitesse est enregistrée à 100 μs ; les horloges internes manquent dans l’export actuel, ce qui limite la comparaison temporelle précise à la fin de la simulation.

<div class="center">

| Indicateur                |                Objectif |   Valeur enregistrée |
|:--------------------------|------------------------:|---------------------:|
| Erreur de position finale |         $\pm1\,\mathrm{mm}$ | $+0.004853\,\mathrm{mm}$ |
| Dépassement de vitesse    |             $\leq1\,\%$ |        $0,03243\,\%$ |
| Excursion en maintien     |        $\leq1\,\mathrm{mm}$ |           0.02199 mm |
| Vitesse finale absolue    | $\leq0.01\,\mathrm{tr/min}$ |     0.0000863 tr/min |

</div>

Les objectifs mécaniques sont atteints sur les échantillons enregistrés, sans que cela constitue une mesure de précision physique d’un ascenseur réel.

![Réponse mécanique du système et erreur de position, obtenues par traitement du CSV 10D3D4. ](figures/10D3D4_Validation_Mecanique.png)

*Réponse mécanique du système et erreur de position, obtenues par traitement du CSV 10D3D4.*

## Analyse des courants

La consigne $i_d=0$ est correctement suivie pendant l’essentiel du cycle, mais trois excursions sont détectées après 10.5 s. Le maximum en valeur absolue atteint 3.324 A. À 13.1099 s, le courant $i_q$ atteint momentanément 5.036 A alors que sa consigne reste proche de −5.604 A. Les anomalies empêchent de conclure à la validation complète de la commande électrique. Le diagnostic doit distinguer une éventuelle incohérence d’angle, un effet numérique et une perturbation effective du courant.

![Courants <span class="math inline"><em>d</em></span> et <span class="math inline"><em>q</em></span> exportés sur la simulation 10D3D4. Les excursions identifiées sont des résultats numériques ; leur origine reste à déterminer. ](figures/10D3D4_Courants_DQ.png)

*Courants <span class="math inline"><em>d</em></span> et <span class="math inline"><em>q</em></span> exportés sur la simulation 10D3D4. Les excursions identifiées sont des résultats numériques ; leur origine reste à déterminer.*

## Diagnostic de l’angle électrique

Un essai distinct, 10D3D4A, a été effectué sur un intervalle limité à 13.15 s, couvrant les deux premiers événements anormaux détectés dans l’essai complet. L’enregistrement de six signaux permet de comparer directement l’angle utilisé par la transformation de Park à l’angle déduit de la vitesse.

Le calcul de référence, avec $p=4$, repose sur $$\theta_{e,ref}(t)=\theta_e(0)+\frac{2\pi p}{60}\int_0^t N(\tau)\,d\tau.$$ Le temps de la vitesse est reconstruit avec l’horloge interne exportée, car le dernier instant nominal de la vitesse, 13.1298 s, diffère de l’instant interne, 13.1499005 s, d’environ 20.1005 ms. L’intégrale est réalisée par la méthode des trapèzes. L’écart angulaire est replié dans $[-\pi,\pi]$ : $$\varepsilon_\theta=\operatorname{atan2}
\left(\sin(\theta_{e,mes}-\theta_{e,ref}),\,
\cos(\theta_{e,mes}-\theta_{e,ref})\right).$$ Le dernier point d’angle, hors de l’intervalle de vitesse enregistré, est exclu de la comparaison. Les sauts apparents de $2\pi$ dus au repliement de l’angle ne constituent pas une anomalie.

<div class="center">

| Indicateur (10D3D4A)                                | Valeur enregistrée |
|:----------------------------------------------------|-------------------:|
| Courant $i_d$ minimal                               |        −0.109854 A |
| Courant $i_d$ maximal                               |         0.084749 A |
| Valeur efficace de $i_d$                            |         0.028727 A |
| Erreur efficace de suivi de $i_q$                   |         0.088331 A |
| Erreur maximale de suivi de $i_q$ (démarrage)       |         2.127735 A |
| Vitesse maximale                                    |   50.014679 tr/min |
| Résidu angulaire maximal absolu                     |       0.000329329° |
| Résidu angulaire efficace (sur les points exportés) |       0.000063822° |
| Nombre de points avec $|i_d|>0.2\,\mathrm{A}$           |                  0 |

</div>

Les valeurs efficaces des courants sont estimées par intégration des données exportées ; la référence de courant est interpolée sur les instants de mesure. Le seuil de 0.2 A est utilisé pour le diagnostic interne, et non comme seuil normatif.

![Courants, vitesse et cohérence angulaire sur l’essai 10D3D4A. L’écart d’angle est exprimé en millidegrés. ](figures/10D3D4A_Diagnostic_Electrique.png)

*Courants, vitesse et cohérence angulaire sur l’essai 10D3D4A. L’écart d’angle est exprimé en millidegrés.*

## Comparaison des excursions de courant

Les deux premiers pics de l’essai complet ne sont pas reproduits sur l’essai de diagnostic. Dans les fenêtres de $\pm3\,\mathrm{ms}$ autour des instants observés initialement, les courants directs maximaux absolus passent respectivement de 3.324229 A à 0.072174 A et de 1.519592 A à 0.072334 A. Le courant quadrature ne change plus anormalement de signe dans la seconde fenêtre.

![Comparaison des deux essais autour des instants 11.8001 s et 13.1099 s, sur les axes de temps exportés des courants. ](figures/10D3D4A_Comparaison_Anomalies.png)

*Comparaison des deux essais autour des instants 11.8001 s et 13.1099 s, sur les axes de temps exportés des courants.*

La cohérence de l’angle utilisée par Park est confirmée sur les données disponibles de l’essai 10D3D4A. Néanmoins, le changement de durée de simulation et de sélection de signaux ne permet pas de démontrer l’origine des excursions initiales. Le troisième pic, à environ 17.95 s, n’appartient pas à la fenêtre de cet essai. Ces résultats ne constituent donc pas une validation complète du comportement électrique sur le cycle entier.

# Freinage dissipatif et énergie disponible

Lorsque le moteur fonctionne en générateur, l’onduleur peut renvoyer de l’énergie vers le condensateur du bus continu. Le hacheur de freinage forme une branche en parallèle sur ce bus. L’interrupteur $T_{FREIN}$ commande la résistance $R_{FREIN}=25\,\Omega$. La commande utilise deux comparateurs et une bascule RS : la résistance est activée au seuil de 580 V, puis désactivée au seuil de 575 V. L’hystérésis évite les commutations répétées autour d’un seuil unique. La résistance de fuite de $10\,M\Omega$ en parallèle de l’interrupteur a été introduite pour stabiliser le modèle de commutation.

![SC04 : hystérésis 580/575 V. Les comparateurs pilotent les entrées S et R de la bascule qui mémorise l’état de commande du frein. ](figures/16A_SC04_Commande_Frein.png)

*SC04 : hystérésis 580/575 V. Les comparateurs pilotent les entrées S et R de la bascule qui mémorise l’état de commande du frein.*

Avec $R_{on}=0,1\,\Omega$, le courant théorique au seuil haut et la puissance impulsionnelle de la résistance sont : $$I=\frac{580}{25+0,1}\simeq23.108\,\mathrm{A},
\qquad P_R=R_{FREIN}I^2\simeq13.35\,\mathrm{kW}.$$ Cette puissance est instantanée ; la contrainte thermique réelle dépend de la durée et de la répétition des impulsions. Sur 10D3D4, le courant maximal mesuré vaut 23.108 A, la tension maximale 580.0109 V et 135 impulsions ont été identifiées. L’énergie dissipée est estimée en intégrant les valeurs exportées : $$E_R=\int R_{FREIN}i_R^2(t)\,dt\simeq1965.45\,\mathrm{J}.$$ Cette énergie est dissipée en chaleur et n’est pas encore stockée. Le futur convertisseur bidirectionnel devra permettre un transfert d’énergie vers les supercondensateurs en mode générateur puis vers le bus continu lors d’une demande de puissance moteur. Le bilan énergétique complet nécessitera les énergies échangées avec le réseau, le stockage, la machine ainsi que les pertes.

![Évolution du bus continu et courant de la branche de freinage, à partir de l’export 10D3D4. ](figures/10D3D4_Bus_DC_Freinage.png)

*Évolution du bus continu et courant de la branche de freinage, à partir de l’export 10D3D4.*

# Convertisseur DC/DC bidirectionnel

## Principe et topologie étudiée

Le convertisseur DC/DC permet de transférer l’énergie dans les deux sens entre le bus du variateur et le stockage, dont la tension est inférieure à celle du bus. Le premier essai (11A) est réalisé sur un circuit indépendant de l’ascenseur, avec deux sources de tension idéales de 565 V et 250 V. La seconde source représente provisoirement le port de stockage : elle peut absorber et fournir de l’énergie, mais sa tension ne varie pas. Le fonctionnement du supercondensateur n’est donc pas encore testé.

Le modèle comporte un demi-pont formé de deux IGBT idéaux et de leurs diodes antiparallèles. Son point milieu $M$ est connecté au port de stockage par une inductance de 10 mH et une résistance série de $0,2\,\Omega$. Le courant $i_L$ est positif du point $M$ vers le stockage et le courant $i_{bus}$ est positif du bus vers le convertisseur. Les bornes négatives des deux sources sont communes. Le convertisseur n’assure pas d’isolation galvanique.

Lorsque $i_L>0$, le transistor haut permet de transmettre l’énergie du bus vers l’inductance et la source de stockage (abaisseur). Durant la roue libre, la diode basse assure la continuité du courant. Lorsque $i_L<0$, le transistor bas permet à la source basse tension de charger l’inductance ; lorsque ce transistor est bloqué, la diode haute conduit vers le bus (élévateur). Les diodes sont indispensables car le courant d’une inductance ne peut pas être interrompu instantanément.

![Schéma électrique de principe du DC/DC bidirectionnel dans le montage intégré final. Le courant positif de L circule vers le stockage ; le contact K_ISO et la résistance de fuite sont en parallèle. ](figures/16A_Puissance_DCDC.png)

*Schéma électrique de principe du DC/DC bidirectionnel dans le montage intégré final. Le courant positif de L circule vers le stockage ; le contact K_ISO et la résistance de fuite sont en parallèle.*

## Dimensionnement de l’inductance et de la commande

En négligeant les chutes des semi-conducteurs et les temps morts, le rapport cyclique $D$ désigne la fraction de période correspondant à la tension haute au point milieu. L’équation moyennée de la branche est $$L\frac{di_L}{dt}=DU_{bus}-U_{sc}-Ri_L.$$ À faible courant, l’équilibre idéal donne $$D_0=\frac{U_{sc}}{U_{bus}}=\frac{250}{565}=0,44248.$$ En conduction continue, pour une fréquence de découpage de 10 kHz, l’ondulation théorique crête à crête s’exprime par $$\Delta i_L \simeq \frac{(U_{bus}-U_{sc})D_0}{Lf}
=\frac{U_{sc}(1-D_0)}{Lf}=1.394\,\mathrm{A}.$$ Ainsi, la valeur de 10 mH a été choisie pour obtenir une ondulation de l’ordre de 1.4 A lors de cet essai à 2 A. Une inductance plus grande diminue l’ondulation mais ralentit la dynamique du courant pour une même correction de tension. La résistance série représente ici une perte résistive de simulation et non l’ESR du stockage.

Pour réguler le courant, le rapport cyclique est commandé par l’anticipation $D_0$ et un correcteur PI, avec $e=i_L^*-i_L$ : $$D=\operatorname{sat}_{[0,1\,;\,0,9]}\left(D_0+K_p e+K_i\int e\,dt\right).$$ La fonction de transfert linéarisée du rapport cyclique vers le courant est $G(s)=U_{bus}/(Ls+R)$. En identifiant le dénominateur de la boucle fermée au polynôme d’un système du second ordre, on obtient $$s^2+\frac{R+U_{bus}K_p}{L}s+\frac{U_{bus}K_i}{L}
=s^2+2\zeta\omega_n s+\omega_n^2.$$ Le choix de dimensionnement est $\zeta=1$, $\omega_n=2\pi\times100\,\mathrm{rad/s}$. D’où $$K_p=\frac{2\zeta\omega_nL-R}{U_{bus}}=0,021887\,\mathrm{A}^{-1},\quad
K_i=\frac{L\omega_n^2}{U_{bus}}=6,98733\,\mathrm{A}^{-1}\mathrm{s}^{-1}.$$ Le PI discret fonctionne à une période d’échantillonnage de 100 μs. Ses limites de sortie sont $0,1-D_0$ et $0,9-D_0$. Le rapport cyclique est converti en modulante $m=2D-1$, puis comparé à la porteuse triangulaire comprise entre $-1$ et $+1$. La commande basse est complémentaire avant insertion du temps mort de 2 μs. Les temps morts modifient la tension moyenne réelle en fonction du sens du courant ; le PI compense en partie cette différence. Les calculs de réglage reposent sur le modèle continu moyenné et ne constituent pas une mesure de bande passante.

## Rôle des composants du banc 11A

| Repère(s) SIMBA                   | Rôle et influence sur le système                                                                                                                                     |
|:----------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repère(s) SIMBA                   | Rôle et influence sur le système (suite)                                                                                                                             |
| `V_BUS`, `V_SC_TEST`, `GND`       | Sources imposant les tensions de 565 V et 250 V, et référence de potentiel commune. La source basse tension représente le port de stockage sans dynamique de charge. |
| `T_H`, `T_B`                      | Interrupteurs IGBT idéaux reliant le point milieu aux rails du bus. Le rapport cyclique contrôle la tension moyenne appliquée à l’inductance.                        |
| `D_H`, `D_B`                      | Diodes antiparallèles permettant la circulation du courant de l’inductance pendant les phases de blocage.                                                            |
| `L_DCDC`, `R_SERIE`               | Inductance de 10 mH limitant la variation du courant et résistance de $0,2\,\Omega$ dissipant une puissance $Ri_L^2$.                                                |
| `I_L`, `I_BUS`                    | Sondes de courant de l’inductance (retour au PI) et du bus (bilan de puissance). La sortie de commande de la seconde sonde n’est pas utilisée.                       |
| `I_ESSAI`, `I_REF`, `ERREUR_I`    | Amplitude de consigne, profil temporel à deux sens et calcul de l’écart de courant.                                                                                  |
| `PI_I`, `D_CMD`, `MOD_PWM`        | Régulation du courant, ajout de l’anticipation et limitation du rapport cyclique, conversion de ce rapport en modulante.                                             |
| `PORTEUSE`, `COMP_PWM`, `NOT_PWM` | Porteuse triangulaire, comparaison et inversion logique. Production des deux commandes complémentaires.                                                              |
| `DT_H`, `DT_B`                    | Application du temps mort aux commandes haute et basse pour éviter leur recouvrement.                                                                                |

## Résultats SIMBA de l’essai bidirectionnel

La durée de l’essai est de 120 ms, au pas fixe de 500 ns. La consigne est nulle jusqu’à 10 ms, augmente jusqu’à 2 A à 20 ms, puis reste constante jusqu’à 60 ms. Elle décroît ensuite jusqu’à −2 A à 70 ms et reste négative jusqu’à la fin. Les courants et les commandes logiques sont enregistrés à chaque pas ; la consigne et le rapport cyclique sont enregistrés toutes les 100 μs. Pour comparer la consigne au courant ondulé, le courant est moyenné par période PWM. Les puissances signées sont $P_{bus}=U_{bus}i_{bus}$ et $P_{sc}=U_{sc}i_L$.

![Courbes issues du CSV de l’essai 11A. L’enveloppe représente les minima et maxima par période PWM. Les zones colorées correspondent aux fenêtres d’analyse en régime établi. ](figures/11A_Validation_Bidirectionnelle.png)

*Courbes issues du CSV de l’essai 11A. L’enveloppe représente les minima et maxima par période PWM. Les zones colorées correspondent aux fenêtres d’analyse en régime établi.*

| Grandeur                             | Charge (35–55 ms) | Décharge (90–115 ms) |
|:-------------------------------------|------------------:|---------------------:|
| Consigne (A)                         |             2,000 |             $-2,000$ |
| Courant moyen $i_L$ (A)              |            2,0323 |            $-1,9686$ |
| Erreur sur courant moyen (%)         |              1,61 |                 1,57 |
| Courant moyen $i_{bus}$ (A)          |            0,9008 |            $-0,8696$ |
| Puissance moyenne $P_{sc}$ (W)       |            508,07 |            $-492,14$ |
| Puissance moyenne $P_{bus}$ (W)      |            508,94 |            $-491,34$ |
| Ondulation moyenne crête à crête (A) |             1,382 |                1,381 |
| Rapport cyclique moyen (%)           |             46,04 |                42,02 |

Valeurs calculées à partir des données exportées de 11A. L’erreur relative est calculée en valeur absolue, rapportée à la consigne de 2 A.

Le courant moyen suit les consignes dans les deux sens ; l’ondulation mesurée est proche de la valeur théorique de 1.394 A. Le rapport cyclique commandé varie autour de $D_0$ pour compenser les chutes résistives et les effets des temps morts. Sur l’essai complet, les valeurs instantanées de $i_L$ restent comprises entre −2.6765 A et 2.9156 A. Ce courant instantané ne doit pas être confondu avec le courant moyen régulé.

![Zoom de quatre périodes PWM en charge et en décharge. Les bandes grises représentent les intervalles pendant lesquels les deux commandes sont nulles. ](figures/11A_Commutations_Ondulation.png)

*Zoom de quatre périodes PWM en charge et en décharge. Les bandes grises représentent les intervalles pendant lesquels les deux commandes sont nulles.*

Sur les 240001 points communs aux signaux logiques, aucun ordre simultané à l’état haut n’est observé. Les 1200 transitions haut–bas et les 1200 transitions bas–haut présentent chacune un intervalle de 2 μs entre le front descendant de la première commande et le front montant de la seconde. La durée cumulée pendant laquelle les deux ordres sont nuls représente 4 % de l’essai (deux temps morts par période de 100 μs). Ces constats portent sur les commandes simulées, et non sur les temps de commutation de composants réels.

## Vérification du bilan énergétique

Le bilan signé du circuit autonome peut être établi à partir des courants enregistrés : $$E_{bus}-E_{sc}=E_R+\Delta E_L,\qquad
E_R=\int R i_L^2\,dt,\qquad
\Delta E_L=\frac12L\left(i_L^2(t_f)-i_L^2(t_i)\right).$$ Sur le palier de charge de 20 à 60 ms, le calcul par intégration trapézoïdale donne $E_{bus}=20.4443\,\mathrm{J}$ et $E_{sc}=20.4039\,\mathrm{J}$. La perte résistive est de 0.034630 J et la variation d’énergie magnétique de 0.005249 J. Le résidu du bilan vaut 0.000564 J.

Sur le palier de décharge de 70 à 120 ms, $E_{bus}=-24.1569\,\mathrm{J}$ et $E_{sc}=-24.2098\,\mathrm{J}$. L’énergie résistive est de 0.039240 J, la variation d’énergie magnétique de 0.012963 J et le résidu de 0.000700 J. Les signes négatifs indiquent le transfert de la source basse tension vers le bus. Le bilan est cohérent avec le modèle idéalisé du convertisseur. Les semi-conducteurs ont été modélisés sans pertes de conduction et de commutation spécifiques ; les résultats ne permettent donc pas d’établir le rendement d’un convertisseur réel. Le comportement est validé numériquement à faible puissance sur les deux sources imposées. Restent à étudier les variations de tension des supercondensateurs, les limites de courant et de tension, la régulation du bus et l’intégration au variateur.

# Modélisation du banc de supercondensateurs

## Association des cellules et dimensionnement

Le stockage est constitué de supercondensateurs, adaptés aux échanges de puissance répétés lors des phases de freinage et de traction. Une cellule seule ne peut pas supporter la tension du stockage requise. Le modèle repris de l’étude de Makar et al. utilise 240 cellules de 400 F et 2.7 V, arrangées en 120 groupes série de deux cellules en parallèle. Chaque groupe présente une capacité de 800 F. La capacité équivalente et la résistance série équivalente (ESR), avec une ESR de cellule de $3\,\mathrm{m}\Omega$, valent : $$C_{eq}=\frac{N_p C_{\mathrm{cell}}}{N_s}
=\frac{2\times400}{120}=6.667\,\mathrm{F},
\qquad
R_{ESR}=\frac{N_s R_{\mathrm{cell}}}{N_p}
=\frac{120\times0,003}{2}=0,18\,\Omega.$$ La tension nominale cumulée est $120\times 2,7=324\,\mathrm{V}$. La plage de fonctionnement étudiée est de 150 à 300 V, ce qui correspond à une tension maximale de 2.5 V par groupe dans l’hypothèse d’un partage parfait des tensions. L’énergie théoriquement utilisable dans cette plage vaut $$E_{\mathrm{utile}}=\frac12 C_{eq}(U_{\max}^2-U_{\min}^2)
=225000\,\mathrm{J}=62.5\,\mathrm{Wh}.$$ Le condensateur est initialisé à 250 V, soit une énergie interne initiale de 208333.33 J. Dans le modèle idéal, la marge d’absorption d’énergie avant d’atteindre 300 V vaut 91666.67 J, tandis que l’énergie disponible jusqu’à 150 V vaut 133333.33 J. Ces valeurs ne tiennent pas compte des pertes et des limitations de courant.

## Circuit équivalent et fonctionnement

L’essai autonome 12A reprend le convertisseur 11A, sans modification de l’inductance, du régulateur PI ni de la modulation. La résistance série de $0,2\,\Omega$ du convertisseur est conservée. La source continue basse tension est remplacée par une résistance série propre au stockage et un condensateur initialisé. Les trois nouveaux composants sont :

`C_SC`  
Capacité équivalente de 6.667 F : elle représente le stockage d’énergie et définit la vitesse de variation de la tension interne.

`R_ESR`  
Résistance de $0,18\,\Omega$ en série avec C_SC : elle représente la chute de tension résistive et les pertes Joule associées au courant du banc.

`VP_SC`  
Sonde de tension différentielle aux bornes extérieures du banc. Elle permet de distinguer la tension utile aux bornes de la tension interne du condensateur. Sa sortie de commande n’est pas utilisée lors de cet essai.

Le courant $i_L$ étant positif vers le stockage, les relations électriques sont $$C_{eq}\frac{dU_C}{dt}=i_L,\qquad
U_{sc}=U_C+R_{ESR}i_L.$$ Lors de la charge, la tension aux bornes du banc est supérieure à la tension interne ; lors de la décharge, la chute de tension résistive inverse son signe. À courant moyen de 2 A, la tension interne augmente de $$\Delta U_C=\frac{I\Delta t}{C_{eq}}=
\frac{2\times0,040}{6,667}=12\,\mathrm{mV}$$ pendant 40 ms, tandis que la différence de tension liée à l’ESR est de 0.36 V. La variation de tension interne est faible du fait de la valeur élevée de la capacité ; il est nécessaire de distinguer clairement cette variation de la tension terminale ondulée.

## Validation de la charge et de la décharge

Le profil de courant, la durée de 120 ms et le pas fixe de 500 ns sont inchangés. Le fichier CSV de l’essai 12A comprend 240001 points pour les deux courants et les deux tensions, sur les mêmes instants, et 1201 points pour la consigne et le rapport cyclique. Les moyennes portent sur les fenêtres de régime établi identiques à celles de 11A.

| Grandeur                             | Charge (35–55 ms) | Décharge (90–115 ms) |
|:-------------------------------------|------------------:|---------------------:|
| Courant de consigne (A)              |             2,000 |             $-2,000$ |
| Courant moyen $i_L$ (A)              |            2,0328 |            $-1,9688$ |
| Erreur relative sur la moyenne (%)   |              1,64 |                 1,56 |
| Courant moyen $i_{bus}$ (A)          |            0,9024 |            $-0,8684$ |
| Tension interne moyenne (V)          |         250,00875 |            250,00462 |
| Tension terminale moyenne (V)        |         250,37465 |            249,65023 |
| Puissance moyenne du banc (W)        |            508,99 |            $-491,49$ |
| Puissance moyenne du bus (W)         |            509,85 |            $-490,66$ |
| Ondulation moyenne crête à crête (A) |             1,382 |                1,380 |
| Rapport cyclique moyen (%)           |             46,05 |                42,01 |

Résultats SIMBA de 12A, calculés sur les données exportées. Les puissances sont signées positivement vers le stockage.

![Courants, tension interne et tension terminale du banc sur 12A. Les plages colorées correspondent aux fenêtres d’analyse du régime établi. ](figures/12A_Validation_Supercondensateurs.png)

*Courants, tension interne et tension terminale du banc sur 12A. Les plages colorées correspondent aux fenêtres d’analyse du régime établi.*

Sur la fenêtre de charge de 20 à 60 ms, $U_C$ augmente de 12.244 mV, proche des 12 mV théoriques. La tension interne atteint 250.014277 V à environ 66.65 ms, lors de l’inversion du courant. Elle vaut 249.999451 V à la fin de la simulation. La tension terminale varie, elle, entre 249.518095 V et 250.527005 V. Ces variations sont cohérentes avec la chute résistive instantanée et l’ondulation de courant. Sur l’ensemble des données, l’écart maximal entre la tension interne exportée et la valeur reconstruite par intégration trapézoïdale de $i_L/C_{eq}$ est inférieur à 0.7 μV. La relation $U_{sc}-U_C=R_{ESR}i_L$ est également vérifiée à la précision des données numériques. Ces vérifications démontrent la cohérence du modèle électrique équivalent, non une mesure sur un supercondensateur réel.

## Bilan énergétique du système de stockage

L’énergie stockée et la puissance dissipée par la résistance interne s’expriment selon : $$E_C=\frac12C_{eq}U_C^2,\qquad
P_{ESR}=R_{ESR}i_L^2.$$ La puissance terminale du banc est $P_{sc}=U_{sc}i_L$. Le bilan du port de stockage et celui de l’ensemble du circuit autonome s’écrivent : $$E_{sc}=\Delta E_C+E_{ESR},\qquad
E_{bus}=\Delta E_C+E_{ESR}+E_{R_{\mathrm{série}}}+\Delta E_L.$$ Les énergies sont intégrées par trapèzes sur les axes temporels communs. Les pertes Joule sont positives dans les deux sens de transfert.

| Grandeur (J)                   |  20–60 ms |    70–120 ms |    0–120 ms |
|:-------------------------------|----------:|-------------:|------------:|
| Énergie bus $E_{bus}$          | 20,480692 | $-24,117455$ | $-0,745618$ |
| Énergie au port $E_{sc}$       | 20,439762 | $-24,171085$ | $-0,845617$ |
| Variation $\Delta E_C$         | 20,407484 | $-24,204217$ | $-0,914744$ |
| Perte $E_{ESR}$                |  0,031182 |     0,035312 |    0,070291 |
| Perte $E_{R_{\mathrm{série}}}$ |  0,034646 |     0,039235 |    0,078101 |
| Variation $\Delta E_L$         |  0,005722 |     0,013700 |    0,020216 |
| Résidu bilan total             |  0,001659 |  $-0,001484$ |    0,000518 |

Bilan énergétique signé du banc et du convertisseur dans 12A.

![Puissances moyennées par période PWM et énergies cumulées à partir des données 12A. La variation de l’énergie interne atteint 23.795 J avant la décharge. ](figures/12A_Bilan_Energetique.png)

*Puissances moyennées par période PWM et énergies cumulées à partir des données 12A. La variation de l’énergie interne atteint 23.795 J avant la décharge.*

Le stockage absorbe puis restitue de l’énergie ; le bilan global présente un résidu de 0.518 mJ à la fin de l’essai. Le solde final d’énergie interne est légèrement négatif en raison des phases de charge et de décharge non symétriques et de la condition initiale préchargée. Le modèle permet de démontrer l’échange bidirectionnel et la dissipation de l’ESR. Il ne permet pas de déduire un rendement matériel : les semi-conducteurs restent idéaux et l’équilibrage des cellules, les fuites, les températures et le vieillissement ne sont pas représentés. La régulation du bus continu, les limites de fonctionnement du stockage et le couplage au variateur doivent être validés séparément.

# Gestion automatique de l’énergie sur le bus continu

## Banc d’essai autonome et principe de commande

Dans les essais 11A et 12A, la source haute tension maintenait la tension du bus à 565 V. Une telle source idéale empêche d’observer une variation de tension et ne permet pas de vérifier une régulation énergétique. Dans l’essai 13A, elle est remplacée par un condensateur $C_{DC}=4.7\,\mathrm{mF}$ initialement chargé à 565 V. Une source de courant commandée représente la puissance injectée par un moteur en mode générateur ou prélevée par un moteur en traction. Il s’agit d’un essai autonome : aucun redresseur ni moteur réel n’y est raccordé.

Le signe des courants mesurés est défini de la manière suivante : $i_{test}$ est positif vers le bus lorsqu’il reçoit de l’énergie de la source, $i_{bus}$ est positif du bus vers le convertisseur DC/DC et $i_L$ est positif vers le banc de supercondensateurs. Le courant $i_f$ est celui de la branche de freinage. La loi des nœuds conduit à $$C_{DC}\frac{\mathrm{d}U_{DC}}{\mathrm{d}t}=i_{test}-i_{bus}-i_f.$$ Pour une perturbation de 0.8 A et en l’absence de compensation, la pente initiale théorique est $0,8/(4,7\times10^{-3})=170.21\,\mathrm{V/s}$. L’énergie du condensateur est $E_{DC}=\tfrac12 C_{DC} U_{DC}^2$, soit 750.18 J à 565 V. Le stockage doit absorber le courant excédentaire en cas d’augmentation de tension et restituer de l’énergie lors d’une diminution de tension.

## Dimensionnement de la boucle externe

La boucle de courant existante possède une pulsation de dimensionnement de $2\pi\times100$ rad/s. On conserve son réglage et on choisit une dynamique nominale externe plus lente, de 20 Hz. Dans le modèle moyen sans pertes, près du point nominal : $$D_0=\frac{250}{565}=0,44248,\qquad i_{bus}\simeq D_0i_L.$$ Une loi proportionnelle active hors d’une bande morte donne localement une dynamique de premier ordre, de constante de temps $C_{DC}/(D_0K_U)$. En posant $D_0K_U/C_{DC}=2\pi\times20$, on obtient $$K_U=\frac{C_{DC}\,2\pi\times20}{D_0}=1.33480\,\mathrm{A/V}.$$ Le choix de deux seuils (560 V et 570 V) évite d’imposer une charge ou une décharge pour les petites variations normales du bus. On définit $\operatorname{sat}_{[a,b]}(x)=\max(a,\min(b,x))$. Le calcul de la référence de courant est $$\begin{aligned}
 i_{\mathrm{ref}}={}&\operatorname{sat}_{[0,2.5]}\bigl(K_U(U_{DC}-570)\bigr)
 \operatorname{sat}_{[0,1]}\left(\frac{300-U_{sc}}{5}\right)\\
 &-\operatorname{sat}_{[0,2.5]}\bigl(K_U(560-U_{DC})\bigr)
 \operatorname{sat}_{[0,1]}\left(\frac{U_{sc}-150}{5}\right).
\end{aligned}$$ La tension $U_{sc}$ est la tension terminale du banc, distincte de la tension interne du condensateur. La consigne de charge est réduite entre 295 V et 300 V et la consigne de décharge entre 155 V et 150 V. Ces fonctions influencent la consigne, non la limitation matérielle du courant ou de la tension. Le courant instantané peut dépasser la consigne à cause de l’ondulation inductive.

Dans le cas nominal de 0.8 A, une estimation en régime établi donne $|i_L|\simeq 0,8/D_0=1.808\,\mathrm{A}$. Une régulation proportionnelle conserve une erreur stationnaire nécessaire à la production d’un courant : le décalage par rapport au seuil actif est environ $0,8/(D_0K_U)=1.355\,\mathrm{V}$. Cette estimation néglige les pertes et les variations du rapport cyclique. La consigne nulle entre les seuils ne signifie pas une absence d’ondulation ni une isolation électrique.

L’anticipation du rapport cyclique est désormais calculée à partir des deux tensions mesurées, au lieu de la constante utilisée en 12A : $$D=\operatorname{sat}_{[0.1,0.9]}\left(u_{PI}+\frac{U_{sc}}{\max(1,U_{DC})}\right).$$ Le terme $u_{PI}$ est produit par le PI de courant conservé. Le dénominateur est borné numériquement pour éviter une division par zéro ; il ne constitue pas un dispositif de précharge. Le modulant $2D-1$ est comparé à la porteuse triangulaire de 10 kHz ; les commandes complémentaires passent par les blocs de temps mort de 2 μs.

## Composants de gestion et freinage de secours

| Repères SIMBA                                                                    | Fonction et influence                                                                                                                                                             |
|:---------------------------------------------------------------------------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `C_DC`, `VP_BUS`                                                                 | Réserve tampon de 4,7 mF et mesure de tension pour décider du sens du courant.                                                                                                    |
| `I_AMPL`, `I_PERT`, `I_MOTEUR_TEST`                                              | Amplitude de 0,8 A, profil temporel à rampes et source de courant commandée. Permettent un essai d’injection puis de prélèvement.                                                 |
| `I_TEST_BUS`, `I_BUS`, `I_L`                                                     | Mesurent le courant injecté, celui entrant dans le DC/DC et celui du banc ; ce dernier sert au retour de la boucle de courant.                                                    |
| `VP_SC`, `I_REF`, `D_CMD`                                                        | Mesure terminale du banc, loi de consigne avec limites, anticipation du rapport cyclique variable.                                                                                |
| `ERREUR_I`, `PI_I`, `MOD_PWM`, `PORTEUSE`, `COMP_PWM`, `NOT_PWM`, `DT_H`, `DT_B` | Commande interne de courant, génération des signaux PWM complémentaires et insertion des temps morts ; réglages conservés de 12A.                                                 |
| `T_H`, `T_B`, `D_H`, `D_B`, `L_DCDC`, `R_SERIE`, `R_ESR`, `C_SC`                 | Étage bidirectionnel et stockage équivalent inchangés. Le courant circule suivant la commande et la continuité inductive.                                                         |
| `SEUIL_ON`, `SEUIL_OFF`, `COMP_FREIN_ON`, `COMP_FREIN_OFF`, `RS_FREIN`           | Comparaisons aux seuils de 580 V et 575 V et bascule mémorisant l’état de freinage (hystérésis).                                                                                  |
| `T_FREIN`, `R_FREIN`, `R_FUITE`, `GND`                                           | Interrupteur de résistance passante 0,1 $\Omega$, résistance de dissipation 25 $\Omega$, résistance de fuite 10 M$\Omega$ en parallèle de l’interrupteur et référence électrique. |

Fonctions des composants du banc d’essai 13A.

La branche résistive constitue un second niveau de régulation : si le stockage ne suffit pas à absorber la puissance et que la tension dépasse 580 V, la bascule commande l’interrupteur. Celui-ci n’est désactivé qu’en dessous de 575 V. L’hystérésis évite une alternance rapide des états au même seuil. Cet essai nominal est destiné à confirmer que cette branche reste inactive ; son activation lorsque le stockage est indisponible nécessite un essai distinct.

## Résultats SIMBA : charge, décharge et régulation

La simulation utilise un pas fixe de 500 ns pendant 300 ms. Le CSV exporté contient 600002 valeurs pour chacun des six signaux électriques (dont une valeur supplémentaire à 300,0005 ms, exclue du bilan demandé de 0 à 300 ms) et 3000 valeurs pour la consigne à 100 μs. Les courants sont moyennés par intégration trapézoïdale sur chaque période PWM. Le profil de perturbation comprend une rampe de 10 à 15 ms vers +0,8 A, un palier jusqu’à 110 ms, une rampe vers zéro jusqu’à 115 ms, puis une rampe vers $-0,8$ A de 125 à 130 ms, un palier jusqu’à 270 ms et un retour progressif à zéro jusqu’à 275 ms. Les mesures confirment les signes de cette injection et de ce prélèvement.

![Tension du bus, consigne et courant du stockage avec enveloppe des commutations, et courants moyens côté bus. Les zones colorées verticales correspondent aux fenêtres de régime établi utilisées pour le tableau. ](figures/13A_Validation_Regulation_Bus.png)

*Tension du bus, consigne et courant du stockage avec enveloppe des commutations, et courants moyens côté bus. Les zones colorées verticales correspondent aux fenêtres de régime établi utilisées pour le tableau.*

| Grandeur moyenne               | Charge (70–100 ms) | Décharge (215–265 ms) |
|:-------------------------------|-------------------:|----------------------:|
| Tension bus (V)                |           571,3366 |              558,6390 |
| Courant perturbateur (A)       |             0,8000 |             $-0,8000$ |
| Consigne $i_{ref}$ (A)         |             1,7859 |             $-1,8155$ |
| Courant $i_L$ (A)              |             1,8175 |             $-1,7852$ |
| Écart relatif des moyennes (%) |               1,77 |                  1,67 |
| Ondulation crête à crête (A)   |             1,3943 |                1,3681 |
| Courant $i_{bus}$ (A)          |             0,7978 |             $-0,7965$ |
| Puissance de la source (W)     |             457,07 |             $-446,91$ |
| Puissance d’entrée DC/DC (W)   |             455,82 |             $-444,98$ |

Résultats mesurés dans les fenêtres de régime établi du CSV 13A.

Le bus varie entre 558.627 V et 571.345 V, en accord avec l’estimation de décalage de 1.355 V au-delà des seuils. La consigne de charge apparaît à 41,9 ms, puis la consigne de décharge à 186,2 ms. Le retard par rapport aux changements de la perturbation résulte notamment de l’énergie tampon du condensateur et de la bande morte. Le bus revient à 560.024 V à 300 ms ; la consigne vaut alors zéro au dernier instant échantillonné. Une loi à bande morte ne force pas la tension à retourner exactement à 565 V.

Le courant de freinage reste inférieur à 57.14 μA, valeur compatible avec la résistance de fuite de 10 M$\Omega$ lorsque l’interrupteur est bloqué ; aucun courant de freinage significatif n’a été détecté. La marge par rapport au seuil de 580 V est de 8.655 V pour ce test. Les deux sens énergétiques sont validés dans les conditions nominales du banc autonome.

Il convient toutefois de distinguer courant de consigne et courant de commutation : $i_{ref}$ varie de $-1,8246$ à $+1,7911$ A, tandis que les extrema instantanés de $i_L$ sont $-2,6187$ A et $+2,5414$ A. La limite de $\pm2.5\,\mathrm{A}$ est respectée par la consigne mais pas par tous les points du courant réel. L’ondulation de l’ordre de 1,4 A explique ce dépassement. La limitation de courant de pointe n’est donc pas démontrée ; un éventuel seuil instantané imposerait de revoir le dimensionnement de l’inductance, la consigne maximale ou une protection appropriée.

## Bilan énergétique du bus et du stockage

Le bilan énergétique global est établi en prenant en compte les deux capacités, l’inductance et les pertes résistives explicites : $$\begin{aligned}
 E_{test} &=\int U_{DC} i_{test}\,\mathrm{d}t,\qquad
 E_{bus}=\int U_{DC}i_{bus}\,\mathrm{d}t,\\
 \Delta E_{DC}&=\tfrac12 C_{DC}\bigl(U_{DC}^2(t)-U_{DC}^2(0)\bigr),\\
 \Delta E_{SC}&=\tfrac12 C_{eq}\bigl(U_C^2(t)-U_C^2(0)\bigr),\\
 \Delta E_L&=\tfrac12 L\bigl(i_L^2(t)-i_L^2(0)\bigr),\\
 E_f&=\int U_{DC}i_f\,\mathrm{d}t,\qquad
 E_R=\int (R_{ESR}+R_{\mathrm{série}})i_L^2\,\mathrm{d}t.
\end{aligned}$$ Le bilan côté bus est $E_{test}\simeq \Delta E_{DC}+E_{bus}+E_f$ et le bilan du DC/DC est $E_{bus}\simeq\Delta E_{SC}+\Delta E_L+E_R$. Les énergies sont calculées sur les mêmes instants électriques par la méthode des trapèzes.

| Grandeur sur 0–300 ms                                      |  Énergie (J) |
|:-----------------------------------------------------------|-------------:|
| Énergie positive injectée par la source                    |    45,609798 |
| Énergie négative prélevée par la source                    | $-65,105649$ |
| Énergie nette source $E_{test}$                            | $-19,495852$ |
| Énergie nette à l’entrée DC/DC $E_{bus}$                   |  $-6,385158$ |
| Variation d’énergie du bus $\Delta E_{DC}$                 | $-13,155044$ |
| Variation d’énergie des supercondensateurs $\Delta E_{SC}$ |  $-6,597400$ |
| Variation d’énergie inductive $\Delta E_L$                 |     0,000002 |
| Pertes ESR stockage                                        |     0,093085 |
| Pertes résistance série DC/DC                              |     0,103427 |
| Énergie branche de frein $E_f$                             |     0,009567 |
| Résidu bilan côté bus                                      |     0,034784 |
| Résidu bilan DC/DC                                         |     0,015727 |
| Résidu bilan global                                        |     0,050511 |

Bilan signé de l’essai 13A. Les résidus ne sont pas assimilés à des pertes physiques identifiées.

![Puissances moyennes, tension interne du stockage, variations d’énergie cumulées et pertes modélisées. ](figures/13A_Bilan_Energetique.png)

*Puissances moyennes, tension interne du stockage, variations d’énergie cumulées et pertes modélisées.*

La tension interne du banc augmente de 19.433 mV, atteint 250.019433 V à 177,65 ms, puis descend à 249.996042 V. La variation de tension interne est faible du fait de la capacité élevée. L’énergie stockée augmente au maximum de 32.390 J, puis diminue de 38.988 J jusqu’à la fin. Le solde négatif est attendu car la durée de prélèvement est supérieure à celle d’injection et le banc est initialement préchargé. La tension terminale reconstruite $U_{sc}=U_C+R_{ESR}i_L$ varie entre 249.545 V et 250.474 V ; elle reste éloignée des limites de consigne 150–300 V.

Le résidu global vaut environ 50.5 mJ, soit 0,0456% de l’énergie échangée en valeur absolue avec la source (110,715 J). Il provient d’écarts non expliqués par les seuls termes explicitement intégrés ; il ne constitue pas une mesure de rendement. La cohérence du modèle de capacité est également vérifiée par intégration de $i_L/C_{eq}$ : l’écart maximal de tension interne est de l’ordre de 2.15 μV. Le résidu du bilan côté bus correspond à un écart maximal d’environ 13.1 mV sur la reconstruction de sa tension par la loi des nœuds.

L’essai confirme la régulation bilatérale du bus en régime nominal et la cohérence du transfert énergétique simulé. La réduction des consignes aux limites du banc, l’activation du frein lorsque le stockage est indisponible, la précharge et la coordination avec le redresseur et l’onduleur restent à vérifier. En particulier, un banc initialement chargé relié à un bus initialement vide peut conduire par la diode haute du DC/DC même en l’absence de commande des interrupteurs. Une stratégie de connexion et d’initialisation est nécessaire avant l’intégration au système complet. Aucun de ces résultats ne constitue une validation matérielle ou une démonstration de la sécurité de l’installation.

# Validation du relais du freinage de secours

## Conditions de l’essai à la limite haute du stockage

Dans l’essai 13A, la tension du stockage est voisine de 250 V et la branche résistive n’est jamais activée. Lorsque la capacité de stockage devient indisponible pour la charge, le bus peut néanmoins continuer à recevoir de l’énergie. L’essai 13B vérifie le relais de la branche résistive lorsque la loi de limitation de charge est active.

Le circuit de puissance, le câblage, les réglages des boucles et la commande à hystérésis restent identiques à ceux de 13A. Seules les conditions initiales et la perturbation sont modifiées : la capacité du bus est initialisée à 574.5 V, légèrement en dessous du seuil de désactivation du frein, et la capacité interne du stockage à 300 V. La source impose une rampe de 0 à +0,8 A entre 5 et 10 ms, un palier à +0,8 A jusqu’à 125 ms et une rampe de retour à zéro jusqu’à 130 ms. L’analyse couvre 150 ms, au pas fixe de 500 ns. En complément des sept scopes de 13A, la sortie logique Q de la bascule est enregistrée afin de comparer la commande à la conduction effective de la branche.

Les seuils ne constituent pas une protection indépendante du stockage. La réduction de charge est calculée selon la tension terminale $U_{sc}=U_C+R_{ESR}i_L$. Avec une tension interne de 300 V, l’ondulation de courant peut faire varier la tension terminale de part et d’autre du seuil de commande ; une petite consigne positive peut donc subsister. Les interrupteurs du DC/DC restent commandés.

## Calcul de l’évolution du bus et du freinage pulsé

Dans le cas où le stockage n’absorbe pratiquement pas de courant net et que le frein est inactif, le courant injecté charge la capacité du bus. La durée approximative de montée entre les deux seuils vaut $$t_{\uparrow}\simeq\frac{C_{DC}(580-575)}{0,8}
 =29.375\,\mathrm{ms}.$$ L’énergie supplémentaire accumulée dans le condensateur du bus pendant cette montée est $$\Delta E_{DC}=\frac12 C_{DC}\left(580^2-575^2\right)
 =13.57125\,\mathrm{J}.$$ Lorsque la bascule active le frein, la branche contient la résistance de $25\,\Omega$ et la résistance passante de l’IGBT de $0,1\,\Omega$. La résistance de fuite est négligeable en état passant dans cette approximation. Le courant et la puissance dissipée par la résistance au voisinage du seuil supérieur valent $$I_f\simeq\frac{580}{25+0,1}=23.1076\,\mathrm{A},\qquad
 P_{R_f}=25I_f^2\simeq13.349\,\mathrm{kW}.$$ La puissance de freinage instantanée est nettement supérieure à la puissance injectée (environ 460 W) : le frein retire rapidement de l’énergie à la capacité pendant de courtes impulsions. Pendant une impulsion, en supposant le courant injecté $I_{test}=0.8\,\mathrm{A}$ constant et le courant net du DC/DC négligeable, l’équation du bus est $$C_{DC}\frac{\mathrm{d}U_{DC}}{\mathrm{d}t}
 \simeq I_{test}-\frac{U_{DC}}{R_\Sigma},
 \qquad R_\Sigma=25,1\,\Omega.$$ La solution entre les niveaux 580 et 575 V donne $$t_{\downarrow}\simeq R_\Sigma C_{DC}
 \ln\left(\frac{580-I_{test}R_\Sigma}{575-I_{test}R_\Sigma}\right)
 =1.058\,\mathrm{ms}.$$ Le rapport de temps de conduction théorique en régime périodique est alors $$\frac{t_{\downarrow}}{t_{\uparrow}+t_{\downarrow}}
 \simeq 3,48\,\%.$$ Il ne s’agit pas d’une commande PWM du frein à fréquence fixe : le rapport de conduction dépend de la puissance excédentaire, des seuils et du temps de réaction. Le modèle utilisé ne dimensionne pas la résistance sur le plan thermique ; il faut distinguer sa puissance crête, l’énergie par impulsion, sa fréquence de répétition et la puissance moyenne sur un cycle complet.

## Résultats SIMBA : activation et désactivation du frein

Le CSV de 13B comporte six signaux électriques synchronisés de 300002 points et deux signaux de commande de 1500 points, échantillonnés à 100 μs. Le point électrique supplémentaire à 150,0005 ms est écarté du bilan de l’intervalle de 0 à 150 ms.

![Tension du bus et courant de freinage sur 150 ms ; détail d’une impulsion. Les plages rouges correspondent à Q=1. ](figures/13B_Validation_Freinage_Secours.png)

*Tension du bus et courant de freinage sur 150 ms ; détail d’une impulsion. Les plages rouges correspondent à Q=1.*

Trois impulsions de freinage sont détectées par la sortie Q et par le courant de la branche. Les bornes des plages logiques et du courant passant coïncident à un pas de solveur près (500 ns). Les durées et tensions suivantes sont déduites des signaux échantillonnés ; les tensions sont celles du bus aux instants de changement de Q.

| Impulsion | Q ON (ms) | Q OFF (ms) | $U_{ON}$ (V) | $U_{OFF}$ (V) | $E_{R_f}$ (J) |
|:----------|----------:|-----------:|-------------:|--------------:|--------------:|
| 1         |      39,8 |       40,9 |     580,0118 |      574,8097 |       14,5530 |
| 2         |      71,5 |       72,6 |     580,0171 |      574,8151 |       14,5532 |
| 3         |     103,1 |      104,2 |     580,0048 |      574,8030 |       14,5526 |

Instants de commutation de la bascule et énergie intégrée de chacune des trois impulsions de freinage. Chaque impulsion dure 1,1 ms.

La tension maximale enregistrée vaut 580.017068 V, soit un dépassement de 17.07 mV du seuil supérieur. Le seuil inférieur est franchi pendant la décharge rapide du bus ; l’arrêt est observé vers 574,80–574,82 V. Ces petits écarts sont compatibles avec les comparateurs et la bascule échantillonnés à 100 μs, en particulier avec la pente de tension plus élevée pendant le freinage que pendant la montée. Ils ne constituent pas une mesure de temps de réponse matériel. La tension minimale globale est 574.473154 V, avant la première injection établie, et la tension finale est 578.766892 V.

Le courant maximal atteint 23.108204 A et la puissance crête dans la résistance 13.349728 kW, valeurs cohérentes avec le calcul. Le temps cumulé de conduction est de 3.3 ms, soit 2,2% des 150 ms de l’essai. La différence par rapport au rapport périodique théorique tient notamment aux périodes de démarrage et de retour à courant injecté nul. La commande à hystérésis assure donc le relais de dissipation dans les conditions simulées.

## Réduction de la charge des supercondensateurs

![Consigne de charge, courant moyen et enveloppes de commutation, tension terminale reconstruite et tension interne du banc. Les plages rouges indiquent les impulsions du frein. ](figures/13B_Stockage_Limite_Haute.png)

*Consigne de charge, courant moyen et enveloppes de commutation, tension terminale reconstruite et tension interne du banc. Les plages rouges indiquent les impulsions du frein.*

La valeur maximale de la référence de charge n’est que de 4.527 mA, contre environ 1.791 A dans l’essai 13A. La moyenne temporelle de cette référence est de 1.109 mA ; le courant moyen réel sur tout l’essai est légèrement négatif ($-0,649$ mA). La consigne est donc fortement réduite, mais l’ondulation de courant persiste : le courant instantané évolue entre $-0,762$ et $+0,871$ A, avec une ondulation moyenne par période de 1.427 A crête à crête. Les changements rapides de tension du bus lors des impulsions de freinage produisent des perturbations transitoires de la régulation interne.

La tension interne reste très proche de 300 V : elle présente un écart maximal positif de 40.36 μV et un écart minimal de $-37,46$ $\mu$V ; sa valeur finale est 299.99998496 V. La tension terminale calculée à partir de la tension interne et du courant, en utilisant la valeur connue de l’ESR, varie de 299.862828 V à 300.156743 V. Le système réduit ainsi l’énergie nette envoyée au stockage, mais ne maintient pas rigoureusement toutes les valeurs instantanées sous 300 V. Le seuil agit sur la référence de charge et non sur une isolation physique ou une protection indépendante de tension. Une marge et des protections propres au banc réel, ainsi que l’équilibrage des cellules, seraient nécessaires pour garantir les limites de fonctionnement matérielles.

## Bilan énergétique du freinage de secours

L’énergie dissipée dans la résistance est calculée à partir du courant mesuré : $$E_{R_f}=\int_0^{0,15} R_f i_f^2\,\mathrm{d}t.$$ Elle est distinguée de l’énergie du port de freinage $E_f=\int U_{DC}i_f\,\mathrm{d}t$, qui comprend également la dissipation du réseau parallèle interrupteur/résistance de fuite. Le bilan de 13A est appliqué aux huit signaux de 13B, en conservant les mêmes signes et la méthode d’intégration trapézoïdale.

| Grandeur sur 0–150 ms                                     | Énergie (J) |
|:----------------------------------------------------------|------------:|
| Énergie injectée par la source $E_{test}$                 |   55,413624 |
| Énergie nette au port bus du DC/DC $E_{bus}$              | $-0,009299$ |
| Variation d’énergie du condensateur bus                   |   11,564034 |
| Variation d’énergie du stockage                           | $-0,030080$ |
| Variation d’énergie de l’inductance                       |   0,0000003 |
| Pertes ESR stockage                                       |    0,004701 |
| Pertes résistance série DC/DC                             |    0,005223 |
| Énergie dissipée dans $R_f$ seule                         |   43,658837 |
| Énergie de l’interrupteur et de la fuite (par différence) |    0,179525 |
| Énergie totale de la branche de frein $E_f$               |   43,838361 |
| Résidu bilan côté bus                                     |    0,020528 |
| Résidu bilan DC/DC                                        |    0,010856 |
| Résidu bilan global                                       |    0,031384 |

Bilan énergétique signé du relais résistif à la limite haute du stockage.

![Puissance pulsée dans la résistance, énergie injectée et dissipée, variation des énergies stockées et résidu global. ](figures/13B_Bilan_Energetique.png)

*Puissance pulsée dans la résistance, énergie injectée et dissipée, variation des énergies stockées et résidu global.*

La résistance dissipe 43.659 J, soit environ 78,79% de l’énergie injectée sur la fenêtre d’observation. La branche de frein complète absorbe environ 79,11% de cette énergie. Une partie reste dans la capacité du bus qui termine l’essai avec 11.564 J de plus qu’à l’initialisation. La variation finale d’énergie interne des supercondensateurs est très faible et négative ($-30,08$ mJ) ; ces résultats confirment l’absence de charge nette significative dans ce scénario. La puissance moyenne dissipée dans la résistance sur les 150 ms vaut 291.06 W, mais la puissance crête reste voisine de 13.35 kW. Ces deux grandeurs s’appliquent uniquement au scénario simulé et non au dimensionnement thermique d’un cycle réel.

Le résidu énergétique global est de 31.38 mJ, soit 0,0566% de l’énergie injectée. La reconstruction de la tension interne du banc par intégration du courant présente un écart maximal de 0.436 μV. La reconstruction du bus par la loi des nœuds présente un écart maximal de 7.565 mV. L’écart de bilan ne doit pas être identifié à un rendement ou à une perte matérielle supplémentaire sans caractérisation.

L’essai confirme le fonctionnement de la limitation de charge et du freinage à hystérésis sur le banc autonome à la limite haute. La limite basse en décharge et le comportement pendant l’initialisation avec le redresseur de l’ascenseur sont distincts de cet essai. La validation du système couplé devra notamment éviter tout transfert non commandé du banc préchargé vers le bus initialement déchargé, et comparer les échanges d’énergie de trajets identiques avec et sans stockage.

# Validation de la limitation de décharge du stockage

## Conditions de l’essai et loi de commande

L’essai 13C vérifie le comportement du convertisseur lorsque le bus nécessite un apport d’énergie mais que le banc de supercondensateurs est à sa limite basse. Le circuit et ses réglages de régulation sont identiques à ceux des essais 13A et 13B. La capacité du bus ($C_{DC}=4.7\,\mathrm{mF}$) est initialisée à 561 V, tandis que la capacité équivalente du banc ($C_{SC}=20/3$ F) est initialisée à 150 V. Le courant de perturbation passe de zéro à $-0,8$ A entre 5 et 10 ms, reste constant jusqu’à 50 ms, puis revient à zéro à 55 ms. La durée totale est de 75 ms avec un pas fixe de 500 ns.

En dessous de 560 V sur le bus, la consigne de courant de décharge prend la forme $$i_{ref}=-\operatorname{sat}_{[0,2.5]}\bigl(K_U(560-U_{DC})\bigr)
 \operatorname{sat}_{[0,1]}\left(\frac{U_{sc}-150}{5}\right).$$ Le premier facteur détermine le courant requis en fonction de la tension du bus. Le second réduit progressivement cette demande entre 155 V et 150 V à la tension terminale du stockage. À 150 V ou en dessous, ce facteur est nul. Le signe négatif correspond à l’énergie transférée du stockage vers le bus. Le bloc `I_REF` réalise cette loi, le bloc `ERREUR_I` compare la consigne à la mesure de `I_L` et le PI agit sur le rapport cyclique. La PWM à 10 kHz, les temps morts et le terme anticipatif du rapport cyclique restent actifs. La limitation de référence n’interrompt donc pas les chemins électriques du convertisseur.

## Évolution théorique de la tension du bus

Sans apport net du DC/DC et sans fuite, la charge retirée du condensateur par les deux rampes et le palier vaut $$\Delta Q=-0,8\left(\frac{0,005}{2}+0,040+\frac{0,005}{2}\right)
 =-0.036\,\mathrm{C}.$$ Par conséquent, $$U_{DC,f}=561+\frac{\Delta Q}{C_{DC}}=553.340426\,\mathrm{V}.$$ L’énergie libérée par cette capacité vaut $$E_{DC,\mathrm{lib}}=\frac12 C_{DC}\left(561^2-U_{DC,f}^2\right)
 =20.058128\,\mathrm{J}.$$ La baisse de tension est attendue : le redresseur n’est pas présent dans ce banc autonome. Le freinage résistif, destiné à limiter une surtension du bus, ne doit pas être activé pendant ce prélèvement.

## Résultats SIMBA et comparaison au calcul

Le CSV exporté comporte six signaux électriques synchronisés de 150001 points et deux signaux logiques/de commande de 751 points, séparés de 100 μs. Les valeurs extrêmes sont calculées sur les échantillons d’origine et les énergies par intégration trapézoïdale sur 0–75 ms.

![Tension du bus comparée au modèle capacitif idéal, courant de prélèvement et commande de frein. La zone grisée représente le palier de courant. ](figures/13C_Validation_Limite_Basse.png)

*Tension du bus comparée au modèle capacitif idéal, courant de prélèvement et commande de frein. La zone grisée représente le palier de courant.*

La tension finale simulée est de 553.327346 V. L’écart avec le calcul idéal est de $-13,08$ mV. La tension minimale observée vaut 553.326395 V et la tension maximale 561.014090 V. Le bus fournit pratiquement toute l’énergie demandée. La sortie Q de la bascule est nulle aux 751 instants enregistrés, et le courant mesuré dans $R_f$ reste entre 55,33 et 56,10 $\mu$A, valeurs compatibles avec la résistance de fuite de 10 M$\Omega$. Le transistor de freinage ne conduit pas de courant significatif.

## Comportement du banc de supercondensateurs

![Référence de décharge, courant moyen et enveloppes de commutation, tension terminale reconstruite et tension interne du banc. ](figures/13C_Stockage_Limite_Basse.png)

*Référence de décharge, courant moyen et enveloppes de commutation, tension terminale reconstruite et tension interne du banc.*

La référence de décharge varie entre zéro et $-3,441$ mA. Sa valeur absolue maximale ne représente que 0,138% de la limite de consigne de 2,5 A. Sa moyenne temporelle vaut $-0,693$ mA. Le courant d’inductance mesuré évolue cependant entre $-0,6591$ et $+0,5747$ A et son ondulation moyenne par période PWM atteint 1.088 A crête à crête. Son courant moyen sur la fenêtre complète vaut $+0,853$ mA, ce qui correspond à un très faible transfert net vers la capacité, et non à une décharge nette.

Le rapport cyclique idéal au voisinage de l’initialisation est $D\simeq 150/561$. En négligeant les pertes et les temps morts, l’ondulation d’inductance est approximativement $$\Delta i_{L,pp}\simeq\frac{150(1-150/561)}{L f_s}
 =1.099\,\mathrm{A},
 \qquad L=10\,\mathrm{mH},\quad f_s=10\,\mathrm{kHz}.$$ Cette valeur est cohérente avec l’ondulation mesurée. En utilisant la relation $U_{sc}=U_C+R_{ESR}i_L$ avec $R_{ESR}=0,18\,\Omega$, la tension terminale reconstituée varie de 149.881349 V à 150.103419 V, alors que la tension interne reste entre 149.999954 V et 150.000016 V. Le courant de commutation produit donc une composante de tension alternative sur l’ESR, susceptible de faire franchir le seuil dans les deux sens. La limitation ne maintient pas rigoureusement toutes les tensions instantanées au-dessus de 150 V et ne constitue pas un dispositif indépendant de protection contre la sous-tension.

## Bilan énergétique

On applique les mêmes conventions de signe que dans les essais précédents. Une valeur négative de $E_{test}$ correspond à une énergie prélevée sur le bus ; une valeur positive de $E_{bus}$ correspond à une énergie entrant dans le DC/DC.

![Puissance de perturbation, énergie libérée par le bus et échanges énergétiques de faible amplitude du stockage et du frein. ](figures/13C_Bilan_Energetique.png)

*Puissance de perturbation, énergie libérée par le bus et échanges énergétiques de faible amplitude du stockage et du frein.*

| Grandeur sur 0–75 ms                          |         Énergie (J) |
|:----------------------------------------------|--------------------:|
| Énergie signée de la source $E_{test}$        |        $-20,058270$ |
| Énergie nette entrant dans le DC/DC           |            0,017103 |
| Variation d’énergie du condensateur bus       |        $-20,092144$ |
| Variation d’énergie du stockage               |            0,012058 |
| Variation d’énergie de l’inductance           |            0,000004 |
| Pertes ESR stockage                           |            0,001355 |
| Pertes résistance série DC/DC                 |            0,001506 |
| Énergie totale de la branche de frein (fuite) |            0,002322 |
| Énergie dans $R_f$ seule                      | $5,81\times10^{-9}$ |
| Résidu bilan global                           |            0,016628 |

Bilan énergétique signé du banc autonome à la limite basse. La ligne $R_f$ est incluse dans l’énergie totale de la branche de frein.

Le banc perd au maximum 46.10 mJ d’énergie interne puis termine avec 12.06 mJ supplémentaires par rapport à l’état initial, une variation comparable à 0,0601% de l’énergie prélevée. Il n’y a pas de décharge nette significative. Le résidu global du bilan vaut 16.63 mJ, soit 0,0829% de l’énergie prélevée. La reconstruction de la tension du bus par la loi des nœuds présente un écart maximal de 5.52 mV et celle de la tension interne par intégration du courant de 2.46 μV. Le résidu est un indicateur de fermeture numérique du bilan et ne constitue pas une perte supplémentaire mesurée.

Les essais 13A, 13B et 13C montrent respectivement le transfert bidirectionnel commandé, le relais du freinage à la limite haute et la réduction de la décharge à la limite basse. Ces essais de courte durée sur un banc autonome ne suffisent pas à établir la sûreté matérielle du stockage. L’intégration au bus de l’ascenseur exige notamment une stratégie empêchant la décharge non commandée des supercondensateurs vers le bus initialement déchargé, y compris par la diode antiparallèle. Une protection matérielle indépendante et la gestion des tensions des cellules sont nécessaires pour une implantation réelle.

# Précharge du bus et séparation temporaire du stockage

## Risque de transfert non commandé et principe retenu

Dans le système complet, le condensateur du bus continu est initialement déchargé, alors que le banc de supercondensateurs peut contenir de l’énergie. Dans le demi-pont du DC/DC, la diode antiparallèle supérieure est orientée de la sortie du bras vers le bus positif. Lorsque le potentiel du banc est supérieur à celui du bus, un courant peut donc circuler du stockage vers le bus à travers l’inductance, même si les deux IGBT sont bloqués. L’inhibition des commandes PWM seule ne constitue pas une déconnexion électrique.

L’essai passif 14A ajoute un interrupteur contrôlé `K_ISO` en série côté positif du stockage. Il reste ouvert pendant la précharge du bus. Une résistance parallèle `R_ISO_FUITE` de $10\,M\Omega$ représente un chemin de fuite du modèle ; le négatif demeure commun. Il ne s’agit pas d’une isolation galvanique. La résistance passante de l’interrupteur est supposée égale à $0,1\,\Omega$. Dans cet essai, la source continue de 565 V représente un redresseur idéal simplifié, la résistance de précharge de $68\,\Omega$ reste en série sans contournement, aucun moteur ni freinage résistif n’est raccordé et les deux commandes de grille sont maintenues à zéro. Les caractéristiques du condensateur bus, de l’inductance, des résistances série et du banc sont conservées.

| Repère                      | Rôle et influence                                                                                                        |
|:----------------------------|:-------------------------------------------------------------------------------------------------------------------------|
| `K_ISO`                     | Interruption commandée du chemin positif du stockage ; permet de retarder son raccordement au bus.                       |
| `R_ISO_FUITE`               | Résistance parallèle de 10 M$\Omega$ ; modélise un faible chemin de fuite à l’état ouvert.                               |
| `CMD_ISO`                   | Expression bornée autorisant la fermeture selon le temps, la tension bus et la marge de tension par rapport au stockage. |
| `PWM_OFF`                   | Constante nulle sur les deux commandes de grille pour isoler l’étude passive de la commande de courant.                  |
| `I_PRE`, `I_L`              | Mesures du courant de précharge et du courant signé du stockage.                                                         |
| `VP_ISO`, `VP_BUS`, `VP_SC` | Mesurent respectivement la tension aux bornes de l’interrupteur, la tension bus et la tension terminale du stockage.     |

Fonctions des composants spécifiques au banc passif.

La variable de commande est construite comme le minimum de trois rampes saturées dans l’intervalle $[0,1]$ : $$c=\min\left(1,\max(0,(t-4)/0,001),
 \max(0,(U_{DC}-550)/5),
 \max(0,(U_{DC}-U_{sc}-50)/5)\right).$$ L’interrupteur se ferme au-dessus de 0,9 et s’ouvre en dessous de 0,1. Les seuils de temps et de tension sont des hypothèses de l’essai, non une qualification de sécurité. Le stockage est initialisé à 250 V et le bus à zéro. La simulation dure 4,05 s avec un pas fixe de 50 $\mu$s, adapté à cet essai sans PWM et non à la simulation des commutations à 10 kHz.

## Dimensionnement et calcul théorique de la précharge

En négligeant les courants de fuite, $$\tau=R_{pre}C_{DC}=68\times 4,7\times10^{-3}=0.3196\,\mathrm{s}.$$ $$U_{DC}(t)=565(1-e^{-t/\tau}),\qquad
 I_{pre}(t)=\frac{565}{68}e^{-t/\tau}.$$ La tension de 550 V est atteinte théoriquement à 1,15976 s et le bus atteint 564,99793 V à 4 s. Le courant initial est de 8,30882 A. La résistance dissipe initialement une puissance de 4,69449 kW, puis cette puissance décroît exponentiellement. Dans le cas idéal de charge complète, l’énergie fournie par la source vaut $C_{DC}565^2=1500,3575$ J, dont la moitié est stockée et l’autre dissipée dans la résistance. Ce calcul ne constitue pas un dimensionnement thermique réel de la résistance.

Le courant de fuite initial attendu, si la diode haute conduit, est approximativement $250/10^7=25$ $\mu$A. Le courant de stockage doit donc rester très faible pendant la précharge, puis lors du raccordement avec les IGBT bloqués.

## Résultats SIMBA

Le CSV contient cinq signaux électriques enregistrés sur 81002 points, dont le point supplémentaire à 4,05005 s est exclu des bilans, et un signal de commande sur 40500 points (axe nominal de 100 $\mu$s, dernier point à 4,0499 s). Les graphiques utilisent les axes exportés propres à chaque signal.

![Comparaison de la précharge simulée au modèle RC, courant de précharge et variation de tension interne du stockage. Le trait vertical indique la fermeture observée électriquement. ](figures/14A_Precharge_Bus_Stockage.png)

*Comparaison de la précharge simulée au modèle RC, courant de précharge et variation de tension interne du stockage. Le trait vertical indique la fermeture observée électriquement.*

La tension de bus atteint 550 V au premier échantillon à 1,15985 s. À 4 s, le bus est à 564,993997 V, soit environ 3,93 mV sous la valeur idéale. À 4,05 s, la tension atteint 564,994247 V ; l’écart maximal absolu au modèle RC est de 3,981 mV. Le courant initial correspond au calcul et décroît jusqu’à environ 84,60 $\mu$A à la fin de l’essai.

## Vérification de la fermeture et du courant de stockage

![Commande de K_ISO, tension à ses bornes et courant du stockage sur l’ensemble de l’essai et au voisinage du raccordement. Les axes numériques et électriques ne sont pas resynchronisés. ](figures/14A_Fermeture_Isolation.png)

*Commande de K_ISO, tension à ses bornes et courant du stockage sur l’ensemble de l’essai et au voisinage du raccordement. Les axes numériques et électriques ne sont pas resynchronisés.*

La commande exportée dépasse 0,9 à 4,0009 s sur son axe nominal. Le premier échantillon électrique correspondant à l’effondrement de la tension de l’interrupteur est à 4,00105 s : elle passe de 25,99758 V à environ 1,30 $\mu$V, cohérent avec une résistance passante de 0,1 $\Omega$ et un courant de 13 $\mu$A. Ce décalage entre les deux axes ne permet pas de mesurer un délai de commutation matériel.

Avant la fermeture, la tension aux bornes du composant atteint $-249,907$ V et le courant le plus négatif vaut $-24,991$ $\mu$A (au premier pas électrique suivant l’initialisation). Cette amplitude est cohérente avec l’estimation de fuite de 25 $\mu$A. Après fermeture, le courant maximal mesuré reste voisin de $+13,00$ $\mu$A. L’ensemble des échantillons respecte l’objectif de courant absolu inférieur à 1 mA fixé pour cet essai passif. La tension interne du banc évolue de 249,999999292 V à 250,000000553 V au maximum. Ces écarts très faibles confirment l’absence de décharge significative dans le modèle ; leur précision apparente n’est pas celle d’une mesure physique. Les éventuels événements plus rapides que le pas de 50 $\mu$s ne sont pas caractérisés.

## Bilan énergétique de la précharge

![Énergie fournie, énergie dissipée dans la résistance de précharge, énergie du bus et échanges de faible amplitude dans le stockage et le port d’isolation. ](figures/14A_Bilan_Energetique.png)

*Énergie fournie, énergie dissipée dans la résistance de précharge, énergie du bus et échanges de faible amplitude dans le stockage et le port d’isolation.*

Les énergies sont calculées sur 0–4,05 s par intégration trapézoïdale des puissances, ou par différence des énergies stockées. Le courant $i_L$ est positif vers le stockage. La puissance $u_{ISO}i_L$ inclut le chemin parallèle à l’interrupteur, car la sonde est placée avant leur séparation.

| Grandeur                                            |          Énergie (J) |
|:----------------------------------------------------|---------------------:|
| Énergie de la source $\int 565i_{pre}\,\mathrm{d}t$ |          1500,462260 |
| Dissipation résistance 68 $\Omega$                  |           750,182953 |
| Énergie finale du bus                               |           750,163473 |
| Variation d’énergie du stockage                     |             0,000921 |
| Énergie nette port d’isolation et fuite             |             0,000762 |
| Pertes résistance série et ESR (calculées)          | $3,21\times10^{-11}$ |
| Variation d’énergie de l’inductance                 | $8,45\times10^{-13}$ |
| Solde non attribué                                  |             0,114151 |

Bilan partiel de la précharge passive. Les puissances individuelles des semi-conducteurs du demi-pont ne sont pas exportées.

Le solde non attribué représente 0,00761% de l’énergie fournie ; il englobe les effets numériques et les contributions non mesurées du demi-pont. Il ne doit pas être interprété comme une perte physique déterminée. La variation minimale d’énergie interne des supercondensateurs est de $-1,180$ mJ et la variation finale de $+0,921$ mJ. L’essai 14A valide ainsi la séparation temporaire du stockage et son raccordement dans les conditions passives simulées. L’activation de la PWM, les transitoires de la boucle de courant et la coexistence avec la séquence réelle de précharge du redresseur restent à caractériser.

# Démarrage actif du convertisseur DC/DC sur bus préchargé (14B)

## Séquence de raccordement et d’autorisation

Le banc autonome reprend le convertisseur bidirectionnel précédent, avec une capacité de bus de 4,7 mF initialisée à 565 V, un banc de supercondensateurs de $20/3$ F initialisé à 250 V, une inductance de 10 mH, une résistance série de 0,2 $\Omega$ et une ESR de 0,18 $\Omega$. Le contact d’isolement K_ISO ajoute une résistance passante de 0,1 $\Omega$ et comporte une fuite parallèle de 10 M$\Omega$. La précharge réelle n’est pas rejouée : l’objectif est d’observer spécifiquement la transition entre le raccordement passif et la modulation à 10 kHz. Le pas fixe est de 500 ns et la durée de 105 ms (210000 intervalles).

La commande de raccordement est définie par $$c=\min\left(1,\max(0,(t-0,005)/0,001),
 \max(0,(U_{DC}-550)/5),
 \max(0,(U_{DC}-U_{sc}-50)/5)\right).$$ Elle commande K_ISO avec les seuils 0,9 à la fermeture et 0,1 à l’ouverture. CMD_START forme une seconde rampe, limitée par $c$ : $$s=\min(c,\min(1,\max(0,(t-0,010)/0,001))).$$ Le comparateur ENABLE_DCDC transforme cette valeur en autorisation binaire au seuil 0,99, avec une période d’échantillonnage de 100 $\mu$s. Ce délai laisse le raccordement se produire avant d’appliquer les impulsions. Les deux portes ET ENABLE_H et ENABLE_B masquent indépendamment la modulation complémentaire avant les blocs DT_H et DT_B. Ces portes ne sont pas échantillonnées à 100 $\mu$s : elles doivent conserver les fronts PWM. Les blocs de temps mort retardent les fronts montants pour empêcher la commande simultanée des deux interrupteurs du demi-pont. La consigne et l’erreur du PI courant sont multipliées par l’autorisation, annulant la demande et l’intégration de l’erreur au démarrage. L’intégrateur n’est cependant pas réinitialisé lors d’une éventuelle désactivation ultérieure. Le délai est une autorisation temporelle, non un retour d’état indépendant du contacteur.

![Séquence de raccordement, autorisation et premiers échanges de courant dans le convertisseur. ](figures/14B_Sequence_Demarrage.png)

*Séquence de raccordement, autorisation et premiers échanges de courant dans le convertisseur.*

Les signaux électriques comportent 210001 points et les trois signaux de commande 1051 points ; les axes d’export sont conservés sans resynchronisation artificielle. La tension de K_ISO s’effondre à 6,0005 ms, de 25,99994 V à 1,28 $\mu$V, caractérisant la fermeture dans le modèle. La première impulsion haute survient à 11,0025 ms, soit 5,002 ms plus tard. Avant cette impulsion, la consigne est nulle et le courant absolu reste inférieur à 13 $\mu$A. Durant les 100 premières microsecondes de modulation, le courant varie de $-0,751$ A à $+0,623$ A.

## Commutations et ondulation de courant

En négligeant les pertes, le rapport cyclique à l’équilibre est $D_0=U_{sc}/U_{DC}=250/565=0,44248$. L’ondulation théorique du courant d’inductance vaut $$\Delta i_{L,pp}=\frac{U_{sc}(1-D_0)}{Lf_{PWM}}
 =\frac{250(1-0,44248)}{0,010\times10000}=1,3938\ \mathrm{A}.$$ Entre 11,1 et 20 ms, avant la perturbation, le courant moyen vaut 0,0326 A et l’ondulation moyenne crête à crête 1,381 A. La différence avec le modèle idéal est d’environ 0,92%.

![Premières impulsions complémentaires du DC/DC et agrandissement du temps mort. ](figures/14B_Temps_Morts_Demarrage.png)

*Premières impulsions complémentaires du DC/DC et agrandissement du temps mort.*

Sur l’ensemble des données, aucun échantillon ne présente les deux commandes actives simultanément. Les 940 transitions de chaque sens (1880 au total) donnent un intervalle de 2 $\mu$s entre le front descendant d’une commande et le front montant de l’autre. Cette vérification est limitée à la résolution de 500 ns et aux signaux simulés : elle ne qualifie pas les délais des composants réels.

## Réponse de la régulation à un appel de courant

La source de courant de test passe de zéro à $-0,8$ A entre 20 et 25 ms, maintient ce courant jusqu’à 85 ms puis revient à zéro à 90 ms. La charge extraite vaut $$Q=0,8(0,0025+0,060+0,0025)=0,052\ \mathrm{C},
 \quad U_{DC,f}^{\mathrm{sans\ soutien}}=565-\frac{Q}{0,0047}=553,936\ \mathrm{V}.$$ Le modèle idéal sans soutien néglige les fuites. Le bus franchit 560 V à 52,051 ms et la consigne de courant devient négative sur l’axe de commande à 52,1 ms. Le signe négatif de $i_L$ traduit une décharge vers le bus. Le rapport cyclique donne une estimation du courant moyen nécessaire : $-0,8/D_0\simeq-1,81$ A.

![Perturbation du bus, soutien du convertisseur, consigne et courant d’inductance mesurés. ](figures/14B_Reponse_Decharge.png)

*Perturbation du bus, soutien du convertisseur, consigne et courant d’inductance mesurés.*

| Grandeur                                         |   Résultat |
|:-------------------------------------------------|-----------:|
| Tension minimale du bus                          |  558,654 V |
| Tension finale à 105 ms                          |  559,986 V |
| Gain final par rapport au bus idéal sans soutien |    6,050 V |
| Consigne minimale                                | $-1,789$ A |
| Courant instantané minimal                       | $-2,615$ A |
| Courant moyen 75–85 ms                           | $-1,749$ A |
| Consigne moyenne 75–85 ms                        | $-1,760$ A |
| Ondulation moyenne 75–85 ms                      |    1,368 A |

Résultats de l’essai de soutien du bus.

La tension reste supérieure au seuil de 550 V, avec une marge minimale de 8,654 V. Aucun nouveau blocage des commandes ni ouverture intempestive de K_ISO n’est observé. La différence moyenne entre la consigne et le courant sur 75–85 ms vaut environ 10,45 mA. La pointe de $-2,615$ A dépasse cependant en valeur absolue la limite de consigne de 2,5 A : cette saturation de référence n’est pas une limitation instantanée du courant de puissance. À la fin de l’essai, la moyenne de courant sur les cinq dernières millisecondes reste de $-0,441$ A pour une consigne moyenne de $-0,130$ A. Le retour complet à l’équilibre n’est donc pas démontré sur cet horizon.

## Bilan énergétique partiel

La variation de l’énergie du bus est calculée à partir des tensions initiale et finale : $$\Delta E_{DC}=\tfrac12 C_{DC}(U_{DC,f}^2-U_{DC,0}^2)=-13,256\ \mathrm{J}.$$ L’intégration de la puissance de la perturbation donne $E_{test}=\int U_{DC}i_{test}\,\mathrm{d}t=-29,146$ J. La différence $\Delta E_{DC}-E_{test}=+15,890$ J représente l’apport net des autres branches du bus. Il est cohérent avec le soutien du convertisseur, mais ne constitue pas une mesure directe de son rendement. La tension du stockage n’est pas exportée ; l’estimation par intégration de $i_L$ avec $C_{sc}=20/3$ F donne une tension finale de 249,99042 V et une variation d’énergie d’environ $-15,965$ J. Ce calcul suppose le modèle capacitif et le signe de courant indiqués. Un bilan complet nécessite les puissances des ports, du freinage et des pertes. L’essai établit le fonctionnement du démarrage actif et du soutien transitoire dans les conditions simulées. L’intégration au redresseur, à la machine et à la précharge réelle ainsi que l’arrêt en défaut sous courant nécessitent des essais distincts.

# Intégration du stockage dans le variateur d’ascenseur (14C)

## Architecture et séquencement

Le modèle plat de référence 10D3D4 conserve les sources triphasées de 400 V, le redresseur, la résistance de précharge de 68 $\Omega$, son interrupteur de contournement, le condensateur de bus de 4,7 mF, le freinage résistif, l’onduleur, la machine PMSM et ses boucles de commande. L’ajout du stockage reprend l’étage bidirectionnel du banc 14B, sans dupliquer la source ou le condensateur de bus. Les trois interfaces sont les deux bornes de C_DC et le signal de mesure VP_DC.Out. Le courant de la sonde DCDC_I_BUS est positif du bus vers le convertisseur ; celui de DCDC_I_L est positif vers le stockage. Le négatif est commun. Le modèle préparé comporte 143 composants, 357 broches et 573 paires de connexions attendues.

L’inductance est inchangée (10 mH), ainsi que la capacité de stockage ($20/3$ F), sa tension initiale (250 V), son ESR (0,18 $\Omega$), la résistance série (0,2 $\Omega$), la résistance passante de K_ISO (0,1 $\Omega$), la fréquence de modulation (10 kHz) et les PI. Les blocs de commande reprennent la loi de gestion de 14B, la référence limitée à $\pm2,5$ A et le calcul anticipatif du rapport cyclique en fonction des tensions mesurées. Les portes ET bloquent les impulsions et les blocs de temps mort retardent les fronts montants de 2 $\mu$s. Une grandeur logique supplémentaire mémorise le raccordement. DCDC_CMD_ISO calcule $$c=\min\left(1,\max(0,(t-4,005)/0,001),
 \max(0,(U_{DC}-550)/5),
 \max(0,(U_{DC}-U_{sc,ext}-50)/5)\right).$$ Le comparateur DCDC_READY reçoit cette valeur et un seuil de 0,99. Le bloc DCDC_RESET_ISO impose la remise à zéro de la bascule DCDC_RS_ISO avant 4,005 s. Lorsque les conditions de raccordement sont réunies, la sortie Q commande la fermeture de K_ISO et reste mémorisée pendant l’essai normal. Cette mémorisation évite une commande de réouverture sous courant en cas de variation de tension. DCDC_ENABLE_DCDC retarde le front montant de Q de 5 ms, de manière à autoriser la PWM du convertisseur et ses régulateurs après le raccordement. Il ne s’agit pas d’une confirmation indépendante de la fermeture du contacteur ni d’une protection en défaut. Le modèle moteur maintient son autorisation de PWM à 4,15 s et le début du déplacement à 4,2 s.

La simulation dure 4,35 s avec un pas fixe de 500 ns et la compression des scopes active, soit 8,7 millions d’intervalles théoriques. Les neuf séries exportées sont analysées sur leurs axes temporels respectifs. Le nombre d’échantillons varie fortement : 9347 pour la tension du bus, 7041101 pour le courant de précharge, 187024 pour le courant inductif, 4 pour l’autorisation, et seulement 2 pour la tension interne des supercondensateurs. La compression ne permet donc pas de reconstruire les transitoires internes de cette dernière tension. Les axes nominaux de vitesse et de référence s’arrêtent à 4,348 s ; les comparaisons de vitesse sont limitées à cet axe exporté, sans prétendre à un recalage exact des instants internes.

![SC05 : logique de raccordement et régulation du DC/DC. Le diagramme indique les seuils du modèle final 15D1 ; le banc 14C utilise la loi de gestion de sa propre configuration. ](figures/16A_SC05_Gestion_DCDC.png)

*SC05 : logique de raccordement et régulation du DC/DC. Le diagramme indique les seuils du modèle final 15D1 ; le banc 14C utilise la loi de gestion de sa propre configuration.*

## Précharge à travers le redresseur réel

![Précharge du bus continu par le redresseur, courant de la résistance de précharge et courant dans le contournement. Les enveloppes représentent les valeurs extrêmes exportées par intervalles de 2 ms. ](figures/14C_Precharge_Reseau.png)

*Précharge du bus continu par le redresseur, courant de la résistance de précharge et courant dans le contournement. Les enveloppes représentent les valeurs extrêmes exportées par intervalles de 2 ms.*

Le bus franchit 550 V à l’échantillon de 1,841711 s. Le courant de précharge maximal vaut 8,25366 A, ce qui donne une puissance instantanée maximale de la résistance de $68\times8,25366^2=4632,36$ W. La tension du bus interpolée à 4 s est de 564,596 V. Le premier courant absolu supérieur à 1 mA dans le bypass est enregistré à 4,0014755 s (ce franchissement n’est pas la date exacte du contact). Le courant de la résistance de précharge est nul après 4 s sur les échantillons enregistrés. La valeur de crête du courant du bypass est de 1,16429 A. Les résultats sont cohérents avec la précharge du modèle de référence, pour lequel la tension de bus interpolée à 4 s vaut 564,496 V. La précharge triphasée diffère de la charge exponentielle d’une source continue idéale de 565 V étudiée en 14A : le redresseur conduit selon la tension instantanée du réseau et la charge du condensateur. $$E_{pre}=68\int_0^{4,35}i_{pre}^2(t)\,\mathrm{d}t\simeq 692,782\ \mathrm{J},
 \qquad E_{DC}(4\,\mathrm s)=\tfrac12 C_{DC}U_{DC}^2(4\,\mathrm s)\simeq749,106\ \mathrm{J}.$$ Le calcul de dissipation est effectué par intégration trapézoïdale sur la grille compressée et ne constitue pas un bilan énergétique du réseau triphasé complet.

## Séquence de raccordement mesurée

![Raccordement électrique du stockage et délai jusqu’à l’autorisation du DC/DC. La tension du contacteur passe de sa valeur ouverte à une valeur cohérente avec sa résistance passante. ](figures/14C_Sequence_Raccordement.png)

*Raccordement électrique du stockage et délai jusqu’à l’autorisation du DC/DC. La tension du contacteur passe de sa valeur ouverte à une valeur cohérente avec sa résistance passante.*

À 4,0060305 s, la tension du contacteur passe de 25,90244 V à environ 1,287 $\mu$V. Elle est compatible avec le courant de fuite de 12,87 $\mu$A et la résistance passante de 0,1 $\Omega$. Le courant absolu maximal avant raccordement vaut 25,00 $\mu$A et le courant entre raccordement et activation reste inférieur à 13,0 $\mu$A. L’autorisation passe de zéro à un à 4,011131 s, soit un intervalle observé de 5,1005 ms après la fermeture électrique. Ce décalage inclut les effets des échantillonnages et de la commutation du modèle. L’autorisation reste active jusqu’à la fin. Après la fermeture, la tension enregistrée du contacteur est cohérente avec $0,1i_L$ (écart maximal estimé par interpolation inférieur à 0,36 $\mu$V). Aucun nouvel événement d’ouverture n’est visible sur cet essai. Les deux commandes de grille ne font pas partie de cet export ; les temps morts et l’absence de recouvrement ne sont donc pas revalidés ici.

## Interaction avec le démarrage du moteur

![Comparaison au démarrage sans stockage (10D3D4). La référence de vitesse est la rampe analytique nominale ; les axes exportés ne sont pas resynchronisés. L’enveloppe du courant et ses moyennes locales de 100 <span class="math inline"><em>μ</em></span>s sont calculées à partir des données compressées. ](figures/14C_Comparaison_Demarrage.png)

*Comparaison au démarrage sans stockage (10D3D4). La référence de vitesse est la rampe analytique nominale ; les axes exportés ne sont pas resynchronisés. L’enveloppe du courant et ses moyennes locales de 100 <span class="math inline"><em>μ</em></span>s sont calculées à partir des données compressées.*

Entre 4 s et 4,35 s, la tension du bus intégrée évolue entre 564,596 et 565,756 V (borne initiale interpolée). Après le début du profil de déplacement à 4,2 s, elle reste comprise entre 565,238 et 565,719 V. Elle ne franchit pas les seuils de soutien (560 V) ni de charge (570 V) une fois le DC/DC autorisé. La consigne de courant de stockage reste donc nulle sur tous les échantillons. Le courant instantané enregistré oscille néanmoins entre $-1,367$ et $+1,347$ A. L’ondulation moyenne locale calculée par intervalles de 100 $\mu$s entre 4,02 et 4,35 s vaut 1,386 A, proche de la valeur idéale $1,394$ A. La moyenne par intervalle varie entre $-0,667$ et $+0,648$ A, avec une modulation proche de 50 Hz visible sur les courbes. La cause exacte de cette composante lente n’est pas isolée ; les variations des tensions d’alimentation et le fonctionnement du PI sont à examiner. La moyenne globale du courant après l’autorisation vaut environ 1,08 mA et sa valeur efficace 0,578 A, estimées sur les axes compressés. Les pertes résistives doivent donc être considérées même en l’absence de demande de charge ou de décharge.

À 4,348 s (dernier point nominal exporté), la vitesse vaut 1,48894 tr/min avec stockage et 1,45917 tr/min sans stockage, à comparer à la consigne théorique $10(4,348-4,2)=1,48$ tr/min. L’écart entre les deux simulations est inférieur à 0,030 tr/min en valeur absolue sur l’axe nominal de 4,2 à 4,348 s. La faible dérive de vitesse avant le mouvement diffère également entre les simulations. Ces observations établissent la cohérence du démarrage mécanique, sans démontrer l’identité exacte des trajectoires ni valider la boucle de position sur un cycle complet.

## Énergies et limites de l’essai

L’énergie du bus finale vaut 751,712 J. La tension interne du stockage n’est enregistrée qu’au début et à la fin : 250 V puis 250,000043215 V. La variation calculée est $$\Delta E_{sc}=\tfrac12\frac{20}{3}(250,000043215^2-250^2)
 \simeq 0,0720\ \mathrm{J}.$$ Il s’agit d’une faible variation nette du modèle, non d’une preuve de récupération en freinage. Avec les valeurs de résistance retenues, l’intégration de $i_L^2$ sur la phase active donne environ 0,0430 J dans la résistance série et l’ESR, et 0,0113 J dans le contacteur fermé. Ces estimations dépendent de la compression et ne représentent pas toutes les pertes. Le bilan ne mesure pas directement l’énergie réseau ou la puissance au port DC/DC. Le démarrage intégré est fonctionnel en régime normal ; il reste à établir le bilan de récupération sur les 22,2 s du cycle et à comparer l’énergie réseau, les pertes et l’énergie dissipée dans le frein avec un modèle de référence dans les mêmes conditions.

# Instrumentation et contrôle du bilan énergétique

## Principe des mesures

L’énergie doit être obtenue par intégration de la puissance instantanée, et non par intégration de courants de commutation fortement décimés. La version 15A ajoute des sondes différentielles et des blocs de calcul et d’intégration au circuit de la version 14C. Les réglages de puissance et de commande ainsi que les connexions entre composants initiaux sont conservés dans le script de génération. Les sondes de tension sont montées en parallèle ; les courants de ligne sont obtenus à partir de la chute de tension sur les résistances série de $0,1\,\Omega$. Le sens positif est celui du réseau vers le pont. $$P_{\mathrm{réseau}}=\sum_{k=1}^{3}u_k i_k,\qquad
 P_{\mathrm{ligne}}=0,1\sum_{k=1}^{3}i_k^2.$$ Les puissances dissipées dans les résistances de précharge et de freinage sont respectivement $u_{\mathrm{pre}}^2/68$ et $u_{\mathrm{frein}}^2/25$. La puissance totale à l’entrée de la branche de freinage vaut $U_{DC}u_{\mathrm{frein}}/25$ ; elle inclut la dissipation dans la résistance et ne doit pas lui être ajoutée. Aux bornes du moteur triphasé sans neutre, la méthode des deux wattmètres donne $P_m=u_{UV}i_U+u_{WV}i_W$ puisque $i_U+i_V+i_W=0$. Le signe positif correspond à la puissance électrique absorbée par la machine. Au port DC/DC, $P_b=U_{DC}i_b$ est positif vers le stockage. Les échanges bruts sont séparés : $$E_{\mathrm{in}}=\int_0^t\max(0,P_b)\,d\tau,\quad
 E_{\mathrm{out}}=\int_0^t\max(0,-P_b)\,d\tau.$$ Le transfert net vers la branche est $E_{\mathrm{in}}-E_{\mathrm{out}}$. Les deux intégrales brutes incluent les échanges de commutation et ne représentent pas séparément une récupération mécanique utile. La dissipation mesurée du DC/DC correspond à $0,38i_L^2+u_{K}i_L$, où $0,38\,\Omega$ réunit la résistance série et l’ESR, et $u_K$ est la tension du contacteur. Les puissances sont évaluées en continu ; dix intégrateurs de constante de temps unité et valeur initiale nulle fournissent les énergies en joules. Les dix-sept sorties d’observation sont échantillonnées à 1 ms, sans réduire la résolution nominale de 500 ns du solveur. Un intégrateur témoin est alimenté par une constante de 1 W : son résultat numérique en joules doit être égal au temps interne exprimé en secondes.

![Contrôle du témoin d’intégration, décalage temporel de l’export et énergies de précharge. ](figures/15A_Integration_Precharge.png)

*Contrôle du témoin d’intégration, décalage temporel de l’export et énergies de précharge.*

L’export 15A contient 4350 points par signal, tous finis et synchronisés sur l’axe exporté. Au dernier point nominal (4,349 s), le temps interne est 4,349487 s ; l’écart maximal entre le temps interne et l’axe exporté est de 487 $\mu$s. Le témoin concorde avec le temps interne à moins de $2\times10^{-15}$ J. La dissipation de précharge vaut 693,039 J, à comparer à l’estimation de 692,782 J en 14C. Le ZIP passe d’environ 106 Mio à 759 Kio ; cette réduction de volume ne prouve pas une accélération équivalente du solveur.

## Contrôle de non-perturbation du démarrage

![Comparaison 14C et 15A sur leurs axes exportés. Les traits verticaux repèrent la fermeture et l’autorisation observées en 14C, ainsi que l’activation nominale du moteur et le début du déplacement. ](figures/15A_Ecart_Demarrage.png)

*Comparaison 14C et 15A sur leurs axes exportés. Les traits verticaux repèrent la fermeture et l’autorisation observées en 14C, ainsi que l’activation nominale du moteur et le début du déplacement.*

Malgré la conservation structurelle du circuit, la simulation instrumentée ne reproduit pas le comportement de la référence. Le bus atteint 598,046 V à 4,013319 s (temps interne), contre un maximum de 565,756 V entre 4 et 4,35 s en 14C. Une dissipation de 85,667 J dans la résistance de freinage apparaît avant le déplacement normal. À cet instant, la puissance moteur intégrée indique un transfert important vers le bus alors que l’autorisation nominale de la PWM moteur est seulement prévue à 4,15 s. La vitesse finale instrumentée atteint 1,780 tr/min, contre 1,489 tr/min au dernier point nominal de la 14C. La différence temporelle des exports est insuffisante pour justifier ces écarts. La cause de la divergence numérique ou de mesure n’est pas établie.

## Fermeture du bilan énergétique

Les énergies stockées dans le condensateur du bus et dans les supercondensateurs sont obtenues par $W=CU^2/2$, en prenant la différence entre les états initial et final. Les résidus aux deux frontières de mesure sont $$\begin{aligned}
 r_b &= E_{\mathrm{réseau}}-E_{\mathrm{ligne}}-E_{\mathrm{pre}}
 -E_{\mathrm{frein,total}}-(E_{\mathrm{in}}-E_{\mathrm{out}})\\
 &\qquad -E_m-\Delta W_{DC}-\Delta W_{L,\mathrm{réseau}},\\
 r_s &= E_{\mathrm{in}}-E_{\mathrm{out}}-\Delta W_{sc}
 -\Delta W_{L,\mathrm{DC/DC}}-E_{\mathrm{pertes,DC/DC}}.
\end{aligned}$$

<div class="center">

| Grandeur à 4,349487 s                |     Énergie (J) |
|:-------------------------------------|----------------:|
| Réseau                               |        1425,315 |
| Pertes ligne                         |           2,034 |
| Précharge                            |         693,039 |
| Branche frein (port total)           |          86,130 |
| Port moteur (signé)                  |      $-653,342$ |
| Entrée brute / sortie brute DC/DC    | 50,735 / 18,355 |
| Entrée nette DC/DC                   |          32,380 |
| Variation énergie bus                |         763,340 |
| Variation énergie supercondensateurs |          18,880 |
| Pertes mesurées DC/DC                |           0,293 |
| Résidu principal                     |         501,733 |
| Résidu DC/DC                         |          13,205 |

</div>

![Énergies cumulées et résidus des bilans pendant le raccordement. Les résidus ne sont pas assimilables à des pertes physiques identifiées. ](figures/15A_Bilan_Energetique.png)

*Énergies cumulées et résidus des bilans pendant le raccordement. Les résidus ne sont pas assimilables à des pertes physiques identifiées.*

Le résidu principal représente environ 35,2% de l’énergie réseau ; le résidu DC/DC représente 40,8% de l’énergie nette entrant dans le convertisseur. Les pertes non instrumentées et les erreurs numériques ou de mesure ne sont pas distinguées par ces résultats. Le contrôle de l’intégrateur témoin est satisfaisant mais la fermeture des bilans et la reproductibilité du démarrage ne le sont pas. Aucune économie d’énergie ni rendement de récupération ne peut être déduit de cet essai. La référence 14C reste le résultat du démarrage fonctionnel ; une validation du cycle complet nécessite une instrumentation dont l’effet sur la simulation a été vérifié séparément.

## Reproductibilité du démarrage avec réduction des scopes

L’essai de contrôle 15A1 reprend la structure de 14C, avec les mêmes composants, paramètres et réglages du solveur. Seuls les deux scopes de courant de précharge et de contournement sont désactivés ; sept signaux de diagnostic sont conservés. Le but est de distinguer l’effet du changement de sélection des scopes de celui de l’instrumentation énergétique ajoutée en 15A.

![Reproductibilité du démarrage : 14C et 15A1 comparées à la 15A instrumentée, puis détail du courant dans l’inductance du DC/DC. Les axes exportés et les données comprimées ne garantissent pas la coïncidence instantanée exacte. ](figures/15A1_Comparaison_Reproductibilite.png)

*Reproductibilité du démarrage : 14C et 15A1 comparées à la 15A instrumentée, puis détail du courant dans l’inductance du DC/DC. Les axes exportés et les données comprimées ne garantissent pas la coïncidence instantanée exacte.*

<div class="center">

| Grandeur                                   |            14C |           15A1 |
|:-------------------------------------------|---------------:|---------------:|
| Maximum du bus (4 à 4,35 s)                |      565,756 V |      565,752 V |
| Tension finale du bus                      |      565,577 V |      565,578 V |
| Fermeture de $K_{ISO}$                     |    4,0060305 s |    4,0060305 s |
| Autorisation DC/DC                         |    4,0111310 s |    4,0111305 s |
| Consigne de courant maximale (module)      |            0 A |            0 A |
| Courant efficace après autorisation (est.) |      0,57755 A |      0,57812 A |
| Vitesse à 4,348 s (axe nominal)            | 1,48894 tr/min | 1,48937 tr/min |
| Variation de l’énergie du stockage (est.)  |       0,0720 J |       0,0858 J |

</div>

Le courant efficace est estimé par quadrature trapézoïdale sur les signaux comprimés entre l’autorisation et la fin. La tension du supercondensateur de 15A1 passe de 250 V à 250,000051477 V ; les deux valeurs exportées donnent une variation nette de $0,0858$ J par la relation $\Delta W=\tfrac12 C_{sc}(U_f^2-U_i^2)$. Le faible transfert net ne démontre pas une récupération mécanique utile. La vitesse finale diffère de 0,029% et le maximum du bus de 0,004 V uniquement. Le démarrage de 14C est donc reproductible sur cet essai, sans reproduire la surtension de 15A. Le fichier ZIP est réduit d’environ 93,4% (106 Mio à 7,1 Mio) ; la durée de calcul n’est pas mesurée dans les fichiers. Le retrait des deux scopes ne suffit pas à provoquer l’anomalie de 15A. Les effets des ajouts de mesure et d’intégration doivent cependant être distingués avant de considérer les bilans énergétiques comme fiables.

## Instrumentation limitée aux signaux existants

La version 15A2 reprend la version 15A1 et ajoute uniquement des blocs de calcul de puissance, des intégrateurs et des sorties de mesure. Aucun nouveau capteur électrique n’est introduit. Les puissances au port du moteur et au port du DC/DC, les pertes résistives mesurables du DC/DC et le témoin d’intégration sont calculés suivant les expressions précédentes. Les six sorties supplémentaires sont enregistrées à 1 ms et le pas nominal du solveur est maintenu à 500 ns.

![Énergies cumulées avec instrumentation complète (15A) et instrumentation limitée (15A2). Le transfert moteur négatif très important de 15A au raccordement n’est pas reproduit. Les échanges bruts du DC/DC ne constituent pas une mesure de récupération nette. ](figures/15A2_Comparaison_Energies_Partielle.png)

*Énergies cumulées avec instrumentation complète (15A) et instrumentation limitée (15A2). Le transfert moteur négatif très important de 15A au raccordement n’est pas reproduit. Les échanges bruts du DC/DC ne constituent pas une mesure de récupération nette.*

Le témoin de 1 W concorde numériquement avec l’horloge interne à moins de $2\times10^{-15}$ J. Les six séries physiques disponibles dans l’export complémentaire (tension bus, tension interne du stockage, courant d’inductance, tension du contacteur, consigne et autorisation) sont identiques à celles de 15A1 sur leurs axes respectifs. Le bus ne présente plus le pic de 598 V ; son maximum entre 4 et 4,35 s est 565,752 V. La vitesse n’est toutefois pas présente dans cet export. La reproductibilité du raccordement est confirmée sur les grandeurs observées, sans mesure directe du démarrage mécanique dans cette version.

## Contrôle de la mesure énergétique du DC/DC

À $t_*=4,349487$ s, dernier temps interne des intégrateurs, l’énergie entrante vaut 20,323158 J et l’énergie sortante 19,559011 J, soit un transfert net de 0,764147 J vers la branche. Les pertes résistives mesurées valent 0,054922 J. Une vérification indépendante des pertes à partir du courant et de la tension du contacteur exportés donne 0,055062 J par quadrature trapézoïdale, soit un écart de 0,000141 J. Les derniers points électriques sont enregistrés à $t_f=4,35$ s ; le stockage n’est renseigné qu’à l’état initial et final. La variation de son énergie à $t_f$ vaut 0,085795 J. Pour estimer sa valeur à $t_*$, la charge écoulée pendant la différence d’instants est approximée sur les points de courant d’inductance comprimés : $$U_{sc}(t_*)\simeq U_{sc}(t_f)
    -\frac{1}{C_{sc}}\int_{t_*}^{t_f}i_L(t)\,dt.$$ Sous l’hypothèse du courant d’inductance égal au courant du condensateur, cette correction conduit à $\Delta W_{sc}(t_*)\simeq0,120491$ J et, avec $L=10$ mH, à $\Delta W_L(t_*)\simeq0,002356$ J. Il s’agit d’estimations fondées sur les courbes comprimées et non de nouvelles mesures.

![Superposition des grandeurs physiques 15A1 et 15A2 et comparaison des termes du bilan au dernier temps interne. Les termes étoilés sont estimés. ](figures/15A2_Controle_Bilan_DCDC.png)

*Superposition des grandeurs physiques 15A1 et 15A2 et comparaison des termes du bilan au dernier temps interne. Les termes étoilés sont estimés.*

Le résidu estimé du bilan de branche vaut $0,764147-0,120491-0,002356-0,054922=0,586378$ J, soit environ 77% du transfert net et 2,9% de l’entrée brute. En utilisant directement la variation de stockage au dernier point électrique, le résidu serait 0,621075 J, avec des instants distincts. L’écart reste significatif devant l’énergie nette et ne peut pas être assimilé à une perte physique déterminée. La concordance des seules pertes résistives ne suffit pas à valider le bilan de transfert. L’énergie moteur finalisée à $-14,995$ J et sa valeur négative avant l’autorisation moteur nécessitent également une vérification des puissances mesurées. Aucun rendement ou gain de récupération n’est déduit de cet essai.

## Vérification indépendante des intégrales au port DC/DC

La version 15A3 ne change que la sélection des scopes de 15A2. Le courant de port est exporté à partir de la sonde déjà présente entre le bus et la branche haute du convertisseur. Les séries de tension du bus, tension interne du stockage, courant d’inductance, énergies et horloge sont identiques aux séries de 15A2 disponibles. Par ailleurs, la capture de vitesse de 15A2 montre visuellement un démarrage à 4,2 s et une vitesse finale proche de 1,49 tr/min ; cette observation ne remplace pas un export numérique de la vitesse.

Le produit $U_{DC}(t)i_b(t)$ est recalculé sur l’union des axes exportés et des bornes de la fenêtre commune. Les deux signaux sont interpolés linéairement entre points ; les passages à zéro du courant sont ajoutés à la grille pour séparer les parties positive et négative du produit. Le produit de deux fonctions linéaires étant quadratique sur chaque intervalle, la règle de Simpson est exacte pour ces interpolants. À $t_*=4,349487$ s, les valeurs sont les suivantes :

<div class="center">

| Énergie        | SIMBA (J) | Recalcul (J) |
|:---------------|----------:|-------------:|
| Entrante brute | 20,323158 |    20,301847 |
| Sortante brute | 19,559011 |    19,577268 |
| Entrante nette |  0,764147 |     0,724579 |

</div>

![Courants de port et d’inductance sur dix périodes de PWM, puis comparaison des intégrales brutes et nettes entre SIMBA et le recalcul sur les données exportées. ](figures/15A3_Integration_Independante.png)

*Courants de port et d’inductance sur dix périodes de PWM, puis comparaison des intégrales brutes et nettes entre SIMBA et le recalcul sur les données exportées.*

Les écarts sur les flux bruts sont de $-0,105\%$ et $+0,093\%$. La différence sur le flux net atteint néanmoins $-5,18\%$, car ce dernier est une soustraction de deux énergies voisines. Les règles de Simpson et des trapèzes donnent ici un résultat net pratiquement identique sur la même grille ; elles partagent cependant l’incertitude d’interpolation sur les signaux comprimés. L’accord des intégrales brutes ne prouve pas l’exactitude des échantillons non exportés.

## Localisation de l’écart de bilan

La variation estimée d’énergie interne des supercondensateurs à $t_*$ reste 0,120491 J, celle de l’inductance 0,002356 J et les pertes mesurées 0,054922 J. En employant l’intégrale recalculée du port, le résidu vaut $$r_s\simeq 0,724579-0,120491-0,002356-0,054922
 \simeq 0,546810\ \mathrm{J}.$$ Le résidu apparaît donc aussi lors du recalcul indépendant ; l’écart de mesure entre les deux intégrations ne suffit pas à l’expliquer. Il représente 75,5% du transfert net recalculé mais seulement 2,7% du flux entrant brut, ce qui illustre la sensibilité d’un bilan effectué en quasi-veille.

![Résidu estimé en reconstruisant la variation de charge du stockage à partir du courant comprimé, depuis l’état initial ou final, puis décomposition du bilan au dernier temps interne. ](figures/15A3_Residus_Energetiques.png)

*Résidu estimé en reconstruisant la variation de charge du stockage à partir du courant comprimé, depuis l’état initial ou final, puis décomposition du bilan au dernier temps interne.*

Avant l’autorisation du DC/DC à 4,01113 s, le transfert net recalculé est déjà de 0,109524 J. À 4 s, le courant de port vaut environ 57,75 $\mu$A alors que le courant d’inductance vaut 2,59 $\mu$A. Cette différence est compatible avec des chemins de courant hors de la branche de stockage, par exemple des conductances de fuite des modèles d’interrupteurs. Le résidu estimé avant activation est 0,1084 J ; il croît aussi pendant la PWM. L’indice ne permet pas de quantifier séparément les pertes des interrupteurs ou les contributions numériques, faute de mesures individuelles. Les estimations de variation de charge depuis l’état initial et depuis l’état final diffèrent en outre d’environ 0,018 J en énergie. Le bilan ne doit donc pas être utilisé pour déduire un rendement avant d’évaluer ces contributions et les incertitudes sur un cycle utile.

## Identification des conductances de blocage du pont DC/DC

L’inventaire 15A4 montre que les modèles d’IGBT idéaux exposent $R_{on}=0$ et $V_f=0$, sans scope individuel ; les diodes exposent $V_f=0$ et des scopes courant et tension. Aucun paramètre de résistance de blocage n’est fourni par l’API consultée. La version 15A5 conserve le circuit et le solveur de 15A3. Les trois traces communes ($U_{DC}$, $i_b$, $i_L$) sont exactement identiques à celles de 15A3, y compris les axes temporels.

Avec $v_{DH}$ et $v_{DB}$ les tensions anode-cathode des diodes haute et basse, et les courants de diode orientés dans le même sens, les tensions des IGBT sont $u_H=-v_{DH}$ et $u_B=-v_{DB}$. Les lois de Kirchhoff donnent $$i_{TH}=i_b+i_{DH},\qquad i_{TB}=i_b-i_L+i_{DB},
 \qquad U_{DC}=u_H+u_B.$$ Le courant de bus entre dans le bras, et le courant $i_L$ sort du point milieu vers le stockage. La puissance absorbée par le pont est donc $$p_{pont}=U_{DC}i_b-u_Bi_L.$$ Elle est également égale à la somme des produits tension-courant des quatre semiconducteurs. La chute de tension du contacteur $v_{iso}$ donne la puissance de l’ensemble contacteur et résistance parallèle, $p_{iso}=v_{iso}i_L$. Les deux résistances série totalisent $0,38\,\Omega$.

![Tensions complémentaires du bras, courants de port et d’inductance sur cinq périodes de PWM, puis courants de fuite avant activation. Les courants des IGBT sont reconstitués par les lois des nœuds. ](figures/15A5_Conductances_Commutations.png)

*Tensions complémentaires du bras, courants de port et d’inductance sur cinq périodes de PWM, puis courants de fuite avant activation. Les courants des IGBT sont reconstitués par les lois des nœuds.*

Avant le démarrage de la PWM, à 4 s, le courant de bus est de $57,75\,\mu$A et le courant d’inductance de $2,59\,\mu$A. Le rapport tension sur courant des quatre semiconducteurs bloqués correspond à environ $10\,\mathrm{M}\Omega$. Il s’agit d’une résistance équivalente déduite des résultats de simulation, non d’une caractéristique constructeur ni d’un réglage accessible. L’intégrale de la puissance du pont avant activation (4,01113 s) atteint 0,108426 J, pour une entrée nette de 0,109524 J. La contribution du pont représente donc 99,0% de cette entrée. Le modèle de conductance $G=10^{-7}\,\mathrm{S}$ par interrupteur conduit à $$p_{fuite}\simeq 2G(u_H^2+u_B^2),$$ dont l’intégrale sur cette même fenêtre vaut également 0,108426 J. La fuite simulée explique ainsi presque tout le transfert de veille.

## Bilan du raccordement et incertitude de commutation

Sur la fenêtre complète de 4,35 s, les signaux comprimés sont interpolés sur une grille commune ; les produits de signaux linéaires sont intégrés par Simpson. Le bilan devient :

<div class="center">

| Terme                               | Énergie (J) |
|:------------------------------------|------------:|
| Entrée nette du port DC/DC          |    0,687910 |
| Absorption estimée du pont          |    0,133993 |
| Contacteur et résistances série     |    0,054972 |
| Variation d’énergie du stockage     |    0,085795 |
| Variation d’énergie de l’inductance |    0,000293 |
| Résidu non attribué                 |    0,412856 |

</div>

La variation du stockage est calculée avec les tensions initiale et finale exportées en 15A3, dont les signaux communs sont reproduits par 15A5. La somme algébrique des quatre puissances de semiconducteurs donne 0,134003 J, à environ $10\,\mu$J de l’estimation aux ports. Cette identité est essentiellement une vérification des conventions et de la fermeture des tensions, pas une validation indépendante de la mesure de chaque interrupteur. Le calcul à partir des conductances équivalentes donne 0,130055 J sur 4,35 s.

![Énergie absorbée par le pont et estimation à partir des conductances de blocage ; décomposition du bilan complet. ](figures/15A5_Bilan_Pont_DCDC.png)

*Énergie absorbée par le pont et estimation à partir des conductances de blocage ; décomposition du bilan complet.*

Pendant la PWM, l’interpolation indépendante des courants et tensions comprimés produit notamment des énergies individuelles négatives sur les diodes, non interprétables comme des pertes physiques. Une dissipation numérique de l’intégration du circuit est également plausible : pour une inductance intégrée par Euler implicite, $v_L=L(i_k-i_{k-1})/\Delta t$ entraîne un terme énergétique supplémentaire $L(i_k-i_{k-1})^2/2$. À titre de diagnostic, sur 4,030–4,040 s, la reconstruction à 500 ns donne 0,019580 J pour ce terme, contre 0,019578 J pour l’écart de travail électrique de l’inductance calculé aux fins de pas. Cette concordance locale ne prouve ni l’algorithme effectivement utilisé par SIMBA ni l’origine de tout le résidu. La reconstruction depuis les signaux comprimés est moins fiable sur la fenêtre entière.

Le résidu restant de 0,413 J est conservé explicitement comme incertitude du bilan de cette phase de démarrage. Il est donc nécessaire de comparer les flux sur le cycle mécanique complet, avec un profil et des conditions initiales identiques, avant de calculer l’économie énergétique ou de conclure à un rendement. Les modèles idéaux ne donnent pas les pertes thermiques d’un convertisseur réel.

# Cycle complet avec stockage et comparaison à la référence

La version 15B prolonge la version 15A5 à 22,2 s avec le même pas fixe de 500 ns, soit 44,4 millions d’intervalles nominaux. Le circuit, le profil de déplacement et les paramètres sont conservés ; seuls la durée et les scopes sont modifiés. Les résultats sont comparés à l’export 10D3D4, sans branche de stockage, réalisé avec le même profil mécanique. Les onze scopes de 15B comprennent les grandeurs mécaniques, la tension du bus et du stockage, le courant de freinage, la consigne de courant du DC/DC et quatre intégrales énergétiques. Les grandeurs électriques de commutation du pont ne sont pas toutes réenregistrées.

## Validation mécanique du cycle

Les échantillons de position et d’énergie à 1 ms sont associés à leur horloge interne `MES_T`, dont le dernier point vaut 22,199410 s pour une abscisse nominale CSV de 22,194 s. Le décalage temporel maximal est de 5,410 ms. La vitesse et la consigne DC/DC ont une période de sortie de 100 $\mu$s et se terminent à l’abscisse nominale 22,149 s ; leur horloge propre n’est pas exportée. La comparaison de la vitesse et de la position entre les deux simulations est faite sur leurs axes nominaux respectifs, sans prétendre à une synchronisation physique à la microseconde. La position terminale et la vitesse au dernier point peuvent néanmoins être comparées directement aux consignes finales.

<div class="center">

| Indicateur                | Sans stockage | Avec stockage |
|:--------------------------|--------------:|--------------:|
| Vitesse maximale (tr/min) |     50,016217 |     50,014514 |
| Dernière vitesse (tr/min) |   $-0,000086$ |   $-0,000142$ |
| Position terminale (m)    |   5,859379853 |   5,859380413 |
| Écart à la cible (mm)     |   $+0,004853$ |   $+0,005413$ |

</div>

Le dépassement de vitesse avec stockage est de 0,029% et l’excursion de position pendant le maintien à partir de 19,2 s sur l’horloge interne est de 0,0283 mm. Les écarts maximaux entre les deux courbes sur les axes exportés après 4,2 s atteignent environ 0,095 tr/min et 1,17 mm ; ces valeurs incluent une incertitude de synchronisation. Les critères de position finale et de vitesse finale sont respectés dans ce modèle. La simulation ne valide ni la précision mécanique d’une installation réelle ni l’absence des anomalies électriques historiques de Park, puisque les courants d et q ne figurent pas dans cet export.

![Comparaison des trajectoires avec et sans supercondensateurs sur les axes exportés et zoom sur le maintien à l’arrêt. ](figures/15B_Comparaison_Mecanique.png)

*Comparaison des trajectoires avec et sans supercondensateurs sur les axes exportés et zoom sur le maintien à l’arrêt.*

## Régulation du bus et réduction du freinage dissipatif

Le DC/DC absorbe l’énergie excédentaire lorsque la tension du bus dépasse 570 V. En 15B, le maximum enregistré est de 571,068 V, à 12,255 s, inférieur de 8,942 V à celui de 10D3D4 (580,011 V). La marge par rapport au seuil d’activation du freinage est de 8,932 V. La consigne positive du DC/DC atteint 1,420 A, en dessous de la limitation de 2,5 A ; aucune consigne de décharge négative n’est enregistrée. Le bus ne descend pas au-dessous du seuil de décharge de 560 V après activation du convertisseur dans ce cycle. La charge augmente lors du palier et de la décélération, conformément au déséquilibre gravitationnel du scénario. Le stockage n’est pas saturé.

![Tension du bus, courant de résistance de freinage et énergie résistive estimée par intégration trapézoïdale de <span class="math inline">25<em>i</em><sub><em>f</em></sub><sup>2</sup></span> sur les axes propres aux signaux comprimés. ](figures/15B_Comparaison_Bus_Freinage.png)

*Tension du bus, courant de résistance de freinage et énergie résistive estimée par intégration trapézoïdale de <span class="math inline">25<em>i</em><sub><em>f</em></sub><sup>2</sup></span> sur les axes propres aux signaux comprimés.*

En l’absence de stockage, le courant de freinage atteint 23,108 A, correspondant à une puissance résistive crête d’environ 13,35 kW. Avec stockage, le courant maximal enregistré n’est que de 57,11 $\mu$A, compatible avec la résistance de fuite de 10 M$\Omega$ de la branche. L’énergie dissipée dans la résistance de 25 $\Omega$ est estimée à 1965,45 J sans stockage, contre $1,74\times10^{-6}$ J avec stockage. L’intégration exacte du carré des interpolants linéaires donne respectivement 1965,15 J et $1,74\times10^{-6}$ J, ce qui vérifie la faible sensibilité à cette règle de quadrature sur les points disponibles, mais pas aux données supprimées par compression. La quasi-suppression du freinage dissipatif est observée dans ce scénario. La résistance de secours doit être conservée, notamment si les supercondensateurs atteignent leur tension maximale ou si le DC/DC n’est pas disponible.

## Énergie accumulée dans les supercondensateurs

La tension interne du stockage passe de 250 V à 251,185929 V. Pour la capacité équivalente $C_{sc}=20/3$ F : $$\Delta Q=C_{sc}(U_f-U_i)=7,9062\ \mathrm{C},
 \qquad \Delta W_{sc}=\frac{C_{sc}}{2}(U_f^2-U_i^2)
 =1981,236\ \mathrm{J}.$$ Le gain d’énergie est d’environ 0,5503 Wh pour ce déplacement ; la faible hausse de tension s’explique par la capacité et la tension initiale élevées. L’état énergétique final est différent de l’état initial, et l’énergie accumulée n’a pas encore été restituée lors d’un trajet consommateur.

![Tension interne, consigne de charge et évolution des échanges bruts et nets au port DC/DC. Les intégrales à 1 ms sont recalées par l’horloge interne. ](figures/15B_Energie_Stockage.png)

*Tension interne, consigne de charge et évolution des échanges bruts et nets au port DC/DC. Les intégrales à 1 ms sont recalées par l’horloge interne.*

À la fin de l’intervalle commun des intégrales, $t_*=22,199410$ s, la tension interne interpolée fournit une variation d’énergie de 1981,237 J, très proche de la valeur au point terminal du solveur. Le bilan au port DC/DC est

<div class="center">

| Grandeur                                     | Énergie (J) |
|:---------------------------------------------|------------:|
| Entrante brute                               |    2509,769 |
| Sortante brute                               |     505,549 |
| Entrante nette                               |    2004,219 |
| Variation de stockage                        |    1981,237 |
| Pertes résistives mesurées                   |       5,600 |
| Résidu avant prise en compte de l’inductance |      17,383 |

</div>

Le courant d’inductance n’est pas exporté ; sa variation d’énergie, l’absorption des interrupteurs et les contributions numériques restent comprises dans le résidu. Celui-ci représente environ 0,87% du transfert net. Les échanges bruts incluent l’ondulation de commutation : une énergie sortante brute ne démontre pas à elle seule une décharge utile. Le travail signé calculé au port moteur vaut $-2023,854$ J, cohérent en ordre de grandeur avec un trajet générateur. L’énergie gravitationnelle théorique associée au déséquilibre de 40 kg sur la course cible vaut $40\times9,81\times5,859375=2299,219$ J. Le rapport entre gain de stockage et énergie gravitationnelle vaut 86,17%, mais ne constitue pas un rendement de conversion mesuré : l’apport réseau, l’énergie du bus, les pertes du moteur et les transitoires manquent au bilan global.

## Limites et comparaison énergétique globale

Le démarrage du cycle long ne reproduit pas exactement l’essai court 15A5 : sur les 4,35 premières secondes, le bus atteint 567,310 V contre 565,752 V précédemment. Le calcul du travail moteur donne déjà environ $-24,29$ J à 4,15 s, avant le mouvement nominal, sans que ce transfert puisse être attribué avec certitude à la récupération mécanique. L’effet de la durée du calcul et du changement de scopes sur la reproductibilité numérique reste à distinguer. Les résultats de position, de tension bus et de stockage du cycle long restent observables, mais aucun bilan complet du réseau ni rendement absolu n’est validé. Pour conclure à une économie d’énergie électrique prélevée au réseau, il faut mesurer la puissance triphasée avec les mêmes conventions et le même profil dans les deux cas, vérifier la non-perturbation du modèle et prendre en compte l’état énergétique final du stockage, voire simuler un trajet de restitution. La comparaison de l’énergie dissipée ne constitue pas une mesure de cette économie.

# Comparaison de l’énergie prélevée au réseau

## Méthode de mesure et de calcul (15C)

Deux configurations sont comparées sur le cycle nominal de 22,2 s : 15C0 sans stockage et 15C1 avec stockage. Les six fichiers CSV répartissent les scopes entre plusieurs exports : courants des trois résistances réseau, tensions simples des trois sources, tension du bus, courant de freinage, vitesse, position et, pour 15C1, tension interne du stockage. Le calcul est effectué sur les axes temporels propres aux grandeurs, sans supposer que les échantillons des différentes courbes sont simultanés.

La puissance triphasée active instantanée est la somme des produits tension–courant : $$p_{\mathrm{r}}(t)=\sum_{k=1}^{3}u_k(t)i_k(t),\qquad
 W_{\mathrm{r}}(t)=\int_0^t p_{\mathrm{r}}(\tau)\ \mathrm{d}\tau .$$ Les tensions sont mesurées aux sources et le signe des courants exportés des résistances réseau est inversé pour obtenir une puissance positive lorsque le réseau fournit de l’énergie. Les trois courants sont contrôlés par la loi des nœuds : sur une grille de contrôle de 10 $\mu$s, la valeur efficace de leur somme est d’environ 50 $\mu$A dans les deux configurations. Les amplitudes des tensions simples sont proches de 326,599 V, ce qui correspond à 400 V efficaces entre phases.

Pour chaque phase, l’union des abscisses des deux signaux permet de reconstruire les interpolants linéaires de la tension et du courant. Sur un intervalle $[t_a,t_b]$ de durée $h$, leur produit est un polynôme du second degré, dont l’intégrale exacte vaut $$W_{k,ab}=\frac{h}{6}
 (2u_ai_a+u_ai_b+u_bi_a+2u_bi_b).$$ Les contributions sont additionnées par périodes réseau de 20 ms, puis cumulées. Un contrôle indépendant avec les tensions ajustées sur des sinusoïdes de 50 Hz donne un écart inférieur à 0,003 J sur chaque bilan global. Cette concordance vérifie le traitement des tensions exportées ; elle ne permet pas de retrouver les informations éventuellement perdues lors de la compression ni de garantir la reproductibilité de plusieurs exécutions. La puissance moyenne est représentée sur des périodes complètes pour ne pas confondre les pulsations du pont redresseur avec la consommation moyenne.

## Consommation du réseau selon les phases du cycle

<div class="center">

| Intervalle                | Sans stockage (J) | Avec stockage (J) |
|:--------------------------|------------------:|------------------:|
| Précharge, 0–4 s          |          1421,322 |          1426,370 |
| Transition, 4–4,2 s       |             2,007 |             7,904 |
| Accélération, 4,2–9,2 s   |             0,811 |             1,847 |
| Palier, 9,2–12,2 s        |             0,045 |             0,045 |
| Décélération, 12,2–19,2 s |             0,104 |             0,105 |
| Maintien, 19,2–22,2 s     |             5,378 |            26,816 |
| Total, 0–22,2 s           |          1429,666 |          1463,086 |
| Après 4,2 s               |             6,337 |            28,813 |

</div>

La précharge domine les deux bilans. La consommation totale vaut respectivement 0,39713 Wh et 0,40641 Wh. Sur ce trajet, l’ajout du stockage entraîne une augmentation nette de l’énergie prélevée : $$\Delta W_{\mathrm{r}}=1463,086-1429,666=33,420\ \mathrm{J},
 \qquad \frac{\Delta W_{\mathrm{r}}}{1429,666}\times100=2,34\,\%.$$ Il ne s’agit pas d’une économie réseau sur ce cycle. Les pertes calculées dans les trois résistances réseau de 0,1 $\Omega$ sont de 2,033 J sans stockage et de 2,042 J avec stockage. Ces pertes font partie de l’énergie prélevée et ne doivent pas lui être ajoutées une seconde fois.

![Puissance moyenne sur une période réseau, énergie cumulée et consommation après la précharge, à partir des six exports de 15C. ](figures/15C_Comparaison_Energie_Reseau.png)

*Puissance moyenne sur une période réseau, énergie cumulée et consommation après la précharge, à partir des six exports de 15C.*

## Récupération et maintien des performances mécaniques

<div class="center">

| Indicateur                          | Sans stockage |        Avec stockage |
|:------------------------------------|--------------:|---------------------:|
| Maximum du bus (V)                  |       580,012 |              571,075 |
| Tension finale du bus (V)           |       565,245 |              565,439 |
| Courant crête de freinage (A)       |        23,108 | $5,711\times10^{-5}$ |
| Énergie dissipée dans $R_f$ (J)     |      1965,152 | $1,744\times10^{-6}$ |
| Variation d’énergie du stockage (J) |             — |             1999,541 |
| Vitesse maximale (tr/min)           |     50,016380 |            50,014831 |
| Dernière vitesse (tr/min)           |   $-0,000229$ |          $-0,000177$ |
| Dernière position (m)               |   5,859376514 |          5,859382004 |
| Écart à la cible (mm)               |   $+0,001514$ |          $+0,007004$ |

</div>

Le courant de freinage est ramené à un niveau compatible avec la résistance de fuite. Son énergie est calculée en intégrant exactement le carré de l’interpolant du courant dans la résistance de 25 $\Omega$. La tension du supercondensateur équivalent de $20/3$ F augmente de 250 V à 251,196859 V, d’où : $$\Delta W_{sc}=\frac{20}{6}(251,196859^2-250^2)
 =1999,541\ \mathrm{J}\simeq0,55543\ \mathrm{Wh}.$$ Cette énergie est disponible dans le modèle à la fin du trajet, mais elle n’a pas encore été restituée à la motorisation. Le rapport de 86,97% entre ce gain de stockage et les 2299,219 J gravitationnels théoriques n’est pas un rendement global : les autres flux et variations d’énergie doivent entrer dans un bilan énergétique fermé.

![Répartition de l’énergie prélevée et comparaison des énergies réseau, freinage et variation de stockage. Ces trois grandeurs ne forment pas à elles seules un bilan fermé. ](figures/15C_Bilan_Comparatif.png)

*Répartition de l’énergie prélevée et comparaison des énergies réseau, freinage et variation de stockage. Ces trois grandeurs ne forment pas à elles seules un bilan fermé.*

Les dernières valeurs de position et de vitesse sont proches de leurs consignes dans les deux configurations. Les abscisses nominales des scopes de vitesse et de position s’arrêtent respectivement à 22,149 et 22,194 s ; aucune horloge interne n’est exportée avec ces signaux. Les courants moteur $d$ et $q$ ne sont pas inclus. Le gain de stockage diffère d’environ 18,3 J de la version 15B, et la tension de bus présente également de petites différences. Il n’est donc pas possible de conclure à une équivalence numérique stricte avec les essais précédents.

## Interprétation du résultat énergétique

La récupération réduit fortement la dissipation dans la résistance et abaisse la tension maximale du bus. L’augmentation de 33,420 J de l’énergie réseau sur ce scénario doit toutefois être distinguée des 1999,541 J accumulés. La comparaison d’une consommation nette nécessite un cycle comprenant aussi un trajet consommateur permettant la restitution de l’énergie. Les configurations doivent alors être soumises au même service mécanique et à des conditions initiales comparables, avec un état énergétique final du stockage identique à l’état initial ou une correction explicitement justifiée. Une économie réseau ne peut être quantifiée sur la seule base de l’énergie accumulée. Le freinage dissipatif reste nécessaire comme dispositif de secours dans le modèle.

# Restitution de l’énergie et comparaison finale (15D)

## Principe du trajet consommateur

Le trajet aller de 15C laisse le stockage à 251,196859 V, avec une énergie supplémentaire de 1999,541 J par rapport à sa tension initiale de 250 V. Pour étudier l’utilisation de cette énergie, les deux modèles sont soumis à un déplacement en sens inverse, de 0 à $-5,859375$ m en coordonnées relatives, à la même charge de 275 kg. La référence de vitesse est l’opposée de celle du trajet aller : accélération de 4,2 à 9,2 s vers $-50$ tr/min, palier jusqu’à 12,2 s, décélération jusqu’à 19,2 s et maintien jusqu’à 22,2 s.

Le couple extérieur gravitationnel conserve son sens : seul le signe du terme inertiel est modifié. En prenant $T_{ext}=48,79094$ N m, $K_t=13,25825$ N m/A et les valeurs d’accélération précédemment établies, les contributions anticipées du courant deviennent, après établissement de la charge, $$i_{q,g}=-3,68004\ \mathrm{A},\qquad
 i_{q,a}=-2,69876\ \mathrm{A},\qquad
 i_{q,d}=+1,92769\ \mathrm{A}.$$ Le courant anticipé total vaut donc environ $-6,379$ A en accélération, $-3,680$ A au palier et $-1,752$ A en décélération. La saturation finale reste fixée à $\pm8$ A. Une enveloppe conservatrice du terme anticipé, incluant la montée progressive du couple extérieur, permet de fixer les bornes du PI résiduel à $$I_{PI,\min}=-8+3,68004+2,69876=-1,62119\ \mathrm{A},
 \qquad I_{PI,\max}=8-1,92769=6,07231\ \mathrm{A}.$$ Les gains des régulateurs ne sont pas modifiés.

L’analyse de la position de retour repose sur la consigne négative et sur la mesure issue de X_CONT. Le bloc historique ERREUR_XREF_DIAG a conservé l’expression analytique de l’aller positif ; sa sortie est inactive et non utilisée dans la commande. Il n’est donc pas exploité pour chiffrer l’erreur finale du retour.

## Priorité de restitution du stockage

Dans la configuration 15D1, le condensateur équivalent du stockage est initialisé à la tension finale mesurée en 15C1. La consigne de décharge du DC/DC est activée pendant le déplacement (4,2–19,2 s), avec des rampes d’autorisation de 10 ms. Son seuil est porté à 567 V, légèrement au-dessus de la crête composée idéale du réseau ($565,685$ V). Cette disposition favorise l’alimentation du bus par le stockage avant la conduction du redresseur. La charge du stockage reste autorisée au-delà de 570 V, et les limitations de courant à $\pm2,5$ A et de freinage à 580/575 V sont conservées.

Le facteur $\min(1,\max(0,(U_{sc,mes}-250)/0,5))$ réduit progressivement la demande de décharge entre 250,5 et 250 V afin de privilégier la restitution de l’énergie précédemment récupérée, et non la consommation du stock initial. La tension mesurée comprend la chute de tension dans la résistance série équivalente ; elle est donc distinguée de la tension interne du condensateur. Cette commande est adaptée au scénario étudié, et ne constitue pas un réglage universel pour l’ensemble des charges et cycles d’un ascenseur.

## Mesure intégrée de l’énergie réseau

Les résistances série des trois phases sont de 0,1 $\Omega$. Des sondes différentielles idéales placées en parallèle sur les tensions sources et sur ces résistances permettent d’obtenir les produits instantanés tension–courant sans enregistrer les courants de commutation bruts. Avec la convention de polarité déterminée en 15C, pour chaque phase $k$, $$i_k=-\frac{u_{R,k}}{0,1},\qquad
 p_k=-10u_k u_{R,k},\qquad
 W_r(t)=\int_0^t\sum_{k=1}^3p_k(\tau)\,\mathrm{d}\tau.$$ Le bloc d’intégration continue a une constante de temps de 1 s et une valeur initiale nulle ; la sortie est exprimée en joules et échantillonnée toutes les millisecondes. Le pas fixe de 500 ns est conservé. La réduction du volume exporté ne signifie donc pas une réduction équivalente du nombre de pas du solveur.

Les six scopes de 15D0 et les huit scopes de 15D1 sont exploitables. Les 22195 points d’énergie, du bus et de l’horloge `FIN_T` partagent la même abscisse nominale. L’horloge interne permet de ramener les mesures d’énergie et de tension au temps du solveur ; le dernier point commun correspond à 22,199410 s. Pour la vitesse et la consigne de courant du DC/DC, les abscisses nominales s’arrêtent à 22,149 s et leur horloge propre n’est pas exportée. La position et la consigne $i_q$ sont présentées sur leurs abscisses nominales. Le scope natif du condensateur de stockage atteint 22,20000049 s.

La précharge jusqu’à 4 s donne 1420,764 J sans stockage et 1425,503 J avec stockage, respectivement 0,558 J et 0,867 J de moins qu’en 15C. Ces écarts inférieurs à 0,07% confortent l’ordre de grandeur et le signe de la mesure intégrée. Ils ne constituent pas une estimation rigoureuse de son erreur sur le trajet entier : les sondes et la nouvelle instrumentation peuvent modifier légèrement la reproductibilité, et le retour ne reproduit pas l’aller.

![SC06 : instrumentation du réseau et des transferts énergétiques avec intégration continue puis échantillonnage des sorties. Les mesures d’énergie ne sont pas des entrées de commande. ](figures/16A_SC06_Bilan_Energetique.png)

*SC06 : instrumentation du réseau et des transferts énergétiques avec intégration continue puis échantillonnage des sorties. Les mesures d’énergie ne sont pas des entrées de commande.*

## Suivi mécanique et fonctionnement du bus

<div class="center">

| Indicateur                       |  Sans stockage |  Avec stockage |
|:---------------------------------|---------------:|---------------:|
| Vitesse minimale (tr/min)        |   $-50,012657$ |   $-50,010573$ |
| Dernière vitesse (tr/min)        |       0,000307 |       0,000147 |
| Dernière position (m)            | $-5,859379832$ | $-5,859384789$ |
| Erreur de position (mm)          |    $-0,004832$ |    $-0,009789$ |
| Consigne $i_q$ minimale (A)      |       $-6,393$ |       $-6,426$ |
| Maximum du bus échantillonné (V) |        565,645 |        571,484 |
| Dernière tension du bus (V)      |        565,234 |        565,413 |

</div>

Le retour à la position cible est obtenu dans les deux cas, avec des erreurs terminales inférieures à 0,01 mm sur les points disponibles. La consigne $i_q$ reste à l’intérieur des limites de courant. Le courant moteur réel et l’ondulation de commutation du bus ne sont pas exportés : le maximum du bus est celui des points échantillonnés à 1 ms et ne garantit pas la valeur crête instantanée. Une faible excursion positive de vitesse avant le retour, atteignant 0,216 tr/min avec stockage, est observable autour de l’activation du variateur. La précision annoncée est uniquement celle du modèle numérique idéal.

![Trajectoire de retour, vitesse et consigne de courant quadrature sur les abscisses nominales des scopes. ](figures/15D_Trajectoire_Retour.png)

*Trajectoire de retour, vitesse et consigne de courant quadrature sur les abscisses nominales des scopes.*

La consigne de décharge du convertisseur descend jusqu’à $-1,774$ A ; une consigne positive maximale de 2,040 A est également enregistrée au démarrage après la précharge. La tension de bus évolue autour de la tension redressée pendant le mouvement. Une consigne de courant ne constitue pas une mesure du courant transféré ; la diminution de l’énergie interne du stockage permet de confirmer une restitution nette.

![Tension du bus échantillonnée et consigne de courant du convertisseur durant le retour. ](figures/15D_Bus_Commande.png)

*Tension du bus échantillonnée et consigne de courant du convertisseur durant le retour.*

## Consommation du retour et énergie restituée

<div class="center">

| Intervalle                | Sans stockage (J) | Avec stockage (J) |
|:--------------------------|------------------:|------------------:|
| Précharge, 0–4 s          |          1420,764 |          1425,503 |
| Transition, 4–4,2 s       |             1,788 |             0,894 |
| Accélération, 4,2–9,2 s   |          1281,047 |            67,030 |
| Palier, 9,2–12,2 s        |           806,109 |           256,361 |
| Décélération, 12,2–19,2 s |           444,156 |           220,225 |
| Maintien, 19,2–22,19941 s |            37,928 |            34,426 |
| Total enregistré          |          3991,792 |          2004,439 |

</div>

L’économie d’énergie réseau observée sur cet essai de retour vaut $$\Delta W_r=3991,792-2004,439=1987,353\ \mathrm{J}
 \qquad\Longleftrightarrow\qquad 49,79\,\%.$$ Après 4,2 s, les consommations respectives valent 2569,240 J et 578,042 J, soit une réduction de 77,50% sur cette fenêtre, qui exclut le démarrage du bus.

La tension interne du stockage passe de 251,196859 V à 250,007494 V. L’énergie nette extraite du condensateur est $$W_{sc,\mathrm{extrait}}=\frac{20}{6}(251,196859^2-250,007494^2)
 =1987,050\ \mathrm{J}.$$ Il reste 12,490 J au-dessus de l’état initial de l’aller (250 V) et environ 99,38% de l’énergie supplémentaire de l’aller a quitté le condensateur. Ce pourcentage n’est pas le rendement du DC/DC : les pertes du stockage et du convertisseur ne sont pas isolées dans cet export. La consommation évitée au réseau est proche de l’énergie nette extraite, mais la différence entre ces grandeurs ne peut pas être assimilée à un rendement ou aux pertes, notamment à cause des états finaux du bus et des changements d’instrumentation.

![Énergie prélevée au réseau sur le retour et variation de l’énergie disponible dans le stockage au-dessus de 250 V. ](figures/15D_Energie_Restitution.png)

*Énergie prélevée au réseau sur le retour et variation de l’énergie disponible dans le stockage au-dessus de 250 V.*

## Bilan sur les deux trajets

La somme des énergies mesurées pendant les deux essais distincts donne :

<div class="center">

| Trajet     | Sans stockage (J) | Avec stockage (J) |
|:-----------|------------------:|------------------:|
| Aller 15C  |          1429,666 |          1463,086 |
| Retour 15D |          3991,792 |          2004,439 |
| Somme      |          5421,458 |          3467,525 |

</div>

$$\Delta W=1953,933\ \mathrm{J}=0,54276\ \mathrm{Wh},
 \qquad
 \frac{5421,458-3467,525}{5421,458}\times100=36,04\,\%.$$ Ce calcul additionne deux essais autonomes, chacun comprenant une précharge du bus continu. Il ne correspond donc pas à un aller-retour continu : la première simulation s’arrête puis la seconde est initialisée avec la tension de stockage finale de la première, tandis que le bus et d’autres états sont réinitialisés. Le stockage final n’est pas exactement à son état initial, puisqu’il reste 12,490 J supplémentaires. Les valeurs sont des énergies réseau mesurées sur le protocole défini, non un bilan fermé à états identiques, ni un taux d’économie annuel ou un rendement global garanti.

![Comparaison des prélèvements au réseau pour chacun des trajets et pour la somme des deux essais autonomes. ](figures/15D_Bilan_Aller_Retour.png)

*Comparaison des prélèvements au réseau pour chacun des trajets et pour la somme des deux essais autonomes.*

La récupération puis la restitution nette du stockage sont ainsi observées dans le modèle sur les scénarios étudiés, ainsi qu’une diminution mesurée du prélèvement réseau lors du trajet consommateur. Les résultats restent limités à la charge choisie, à la trajectoire réduite et aux composants modélisés. Les courants moteur rapides, les pertes thermiques détaillées, les protections matérielles et les conditions réelles d’exploitation ne font pas partie de cette comparaison finale.

# Inventaire fonctionnel du montage final 15D1

Le modèle original 15D1 comprend 173 composants, 433 broches et 682 paires de broches connectées (144 nœuds contenant au moins deux broches et 19 broches sans autre broche sur leur nœud). La lecture du graphe a été effectuée sans modifier le modèle. Les familles SC01 à SC06 sont des regroupements fonctionnels documentaires : 104 composants de commande et de mesure ; les 69 autres composants restent dans le circuit principal, incluant l’ensemble de la puissance et les sondes physiques. Les schémas fonctionnels n’introduisent aucune modification du câblage simulé. Cet inventaire couvre les 173 repères du design final, en regroupant les composants répétitifs de même fonction.

<div class="center">

| Famille                               | Nombre de composants |
|:--------------------------------------|---------------------:|
| Circuit principal et sondes physiques |                   69 |
| SC01 – Trajectoire, position, vitesse |                   17 |
| SC02 – Commande FOC                   |                   20 |
| SC03 – PWM et temps morts             |                   20 |
| SC04 – Freinage de secours            |                    5 |
| SC05 – Gestion du DC/DC               |                   18 |
| SC06 – Bilan énergétique              |                   24 |
| Total                                 |                  173 |

</div>

## Circuit principal : réseau, conversion et mécanique

| Repères SIMBA                                        | Rôle et influence sur le fonctionnement                                                                                                                      |
|:-----------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                        | Rôle et influence sur le fonctionnement (suite)                                                                                                              |
| `V1_L1`, `V2_L2`, `V3_L3`                            | Sources sinusoïdales triphasées 50 Hz ; amplitude de phase 326,60 V (400 V composés efficaces). Établissent la source d’énergie électrique.                  |
| `R_RESEAU_1`, `R_RESEAU_2`, `R_RESEAU_3`             | Trois résistances série de 0,1 $\Omega$ : pertes ohmiques, amortissement et mesure du courant réseau par chute de tension.                                   |
| `L_RESEAU_1`, `L_RESEAU_2`, `L_RESEAU_3`             | Trois inductances de 100 $\mu$H : représentent l’impédance inductive du réseau et limitent les variations rapides du courant.                                |
| `Ground1`                                            | Point de référence électrique commun aux trois sources ; ne représente pas à lui seul une protection de terre physique.                                      |
| `D1`, `D2`, `D3`, `D4`, `D5`, `D6`                   | Pont à six diodes idéales (chute passante nulle). Redresse les trois tensions ; transfert réseau vers bus uniquement.                                        |
| `R_PRECHARGE`, `K1_BYPASS`                           | Résistance de 68 $\Omega$ et interrupteur de contournement : limitent le courant d’appel, puis retirent la résistance du chemin principal.                   |
| `C_DC`, `VP_DC`                                      | Condensateur 4,7 mF initialement à 0 V : tampon énergétique du bus. La sonde de tension VP_DC fournit la mesure à SC04, SC05 et SC06.                        |
| `T_U_H`, `T_U_B`, `T_V_H`, `T_V_B`, `T_W_H`, `T_W_B` | Six IGBT idéaux ; chaque paire relie une phase à l’un des deux rails du bus. Les entrées Gate viennent des temps morts SC03.                                 |
| `D_U_H`, `D_U_B`, `D_V_H`, `D_V_B`, `D_W_H`, `D_W_B` | Six diodes antiparallèles : continuité du courant statorique inductif et chemin de régénération vers le bus.                                                 |
| `I_U`, `I_V`, `I_W`                                  | Sondes de courant des phases : mesure pour la transformation abc/dq. Les phases U et W participent aussi au calcul de puissance électrique moteur.           |
| `U_UV`, `U_WV`                                       | Sondes différentielles des tensions composées $u_{UV}$ et $u_{WV}$ pour la méthode des deux wattmètres.                                                      |
| `PMSM_ASCENSEUR`                                     | PMSM à 4 paires de pôles ; $R_s=0,67~\Omega$, $J=34,16824$ kg m$^2$, $B=0$. Convertit énergie électrique et mécanique ; fournit l’angle électrique.          |
| `COUPLE_REF`, `CHARGE_CONTROLEE`                     | Profil temporel du couple extérieur : nul avant 4,2 s, rampe vers +48,79094 N m à 4,7 s ; charge mécanique contrôlée appliquant ce couple au port mécanique. |
| `CHARGE_MECANIQUE`                                   | Charge mécanique constante réglée à zéro ; ne modélise pas un frottement supplémentaire.                                                                     |
| `VITESSE_RPM`, `COUPLE_MOTEUR`                       | Sondes mécaniques ; gain de vitesse $60/(2\pi)$ pour obtenir les tr/min. Le couple est une sortie de diagnostic, non une boucle de retour.                   |
| `R_FREIN`, `T_FREIN`, `R_FUITE`                      | Branche dissipative : 25 $\Omega$, IGBT commandé ($R_{on}=0,1~\Omega$), fuite de 10 M$\Omega$ en parallèle de T_FREIN.                                       |
| `V_DIAG_Q`, `R_DIAG_Q`, `GND_DIAG_Q`                 | Source de tension contrôlée par Q, charge 1 k$\Omega$ et référence locale. Branche indépendante pour observer la sortie logique du frein.                    |
|                                                      |                                                                                                                                                              |

## Circuit principal : convertisseur de stockage et sondes

| Repères SIMBA                    | Rôle et influence sur le fonctionnement                                                                                                                                 |
|:---------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                    | Rôle et influence sur le fonctionnement (suite)                                                                                                                         |
| `DCDC_T_H`, `DCDC_T_B`           | Deux IGBT idéaux du demi-pont bidirectionnel, commandés en PWM complémentaire (SC05).                                                                                   |
| `DCDC_D_H`, `DCDC_D_B`           | Diodes antiparallèles du demi-pont, chemins de roue libre et de restitution.                                                                                            |
| `DCDC_L_DCDC`, `DCDC_R_SERIE`    | Inductance 10 mH, courant initial nul ; résistance série 0,2 $\Omega$. Contrôlent l’ondulation et les pertes ohmiques.                                                  |
| `DCDC_I_BUS`, `DCDC_I_L`         | Mesurent le courant entrant au port bus et le courant d’inductance positif vers le stockage. La seconde sonde ferme la boucle de courant ; les deux servent aux bilans. |
| `DCDC_K_ISO`, `DCDC_R_ISO_FUITE` | Interrupteur commandé (0,1 $\Omega$ passant, seuils 0,9 et 0,1) et résistance de fuite 10 M$\Omega$ en parallèle. Découplent temporairement la branche de stockage.     |
| `DCDC_VP_ISO`                    | Sonde de tension de l’interrupteur d’isolation ; permet de calculer $u_{iso}i_L$.                                                                                       |
| `DCDC_R_ESR`, `DCDC_C_SC`        | Résistance série équivalente 0,18 $\Omega$ et condensateur 6,6667 F. Tension initiale de 15D1 : 251,196859 V, énergie issue de l’aller.                                 |
| `DCDC_VP_SC`                     | Mesure de tension aux bornes externes du stockage, incluant la chute dans l’ESR. Utilisée dans le rapport cyclique, les seuils et le raccordement.                      |
| `FIN_U1`, `FIN_U2`, `FIN_U3`     | Sondes différentielles aux bornes des trois sources pour la puissance instantanée réseau.                                                                               |
| `FIN_UR1`, `FIN_UR2`, `FIN_UR3`  | Sondes de tensions des résistances réseau de 0,1 $\Omega$ ; polarité retenue $i_k=-u_{R,k}/0,1$.                                                                        |
|                                  |                                                                                                                                                                         |

## SC01 : trajectoire, position et vitesse

| Repères SIMBA                      | Rôle et influence sur le fonctionnement                                                                                                                                                                      |
|:-----------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                      | Rôle et influence sur le fonctionnement (suite)                                                                                                                                                              |
| `N_MAX`, `N_REF`, `X_REF`          | Limite de vitesse 50 tr/min ; trajectoires temporelles vitesse et position (négatives lors du retour 15D1).                                                                                                  |
| `X_CONT`, `CORR_POSITION`, `N_CMD` | Intègre N avec constante de temps 76,8 s ; calcule la correction proportionnelle de position (30,72 tr/min/m, saturée à $\pm$<!-- -->2 tr/min) ; ajoute cette correction à N_REF.                            |
| `ERREUR_VITESSE`, `PI_VITESSE`     | Écart entre vitesse commandée et mesurée ; PI à 1 ms, $K_p=K_i=1,099044$ ; limites résiduelles $[-1,62119;6,07231]$ A au retour.                                                                             |
| `IQ_COMP_GRAV`, `IQ_REF`           | Addition de compensation gravitationnelle et inertielle (signes du retour) au PI ; saturation $\pm$<!-- -->8 A ; produit par ENABLE_PWM pour fournir le courant quadrature demandé.                          |
| `V_CABINE`, `X_MES`                | Conversion N en vitesse cabine (1/76,8 m/s par tr/min) et ancien intégrateur discret à 1 ms. Branche de comparaison ; pas de retour dans CORR_POSITION.                                                      |
| `X_CONT_ECH`, `N_DIAG_ECH`         | Copies échantillonnées de la position (1 ms) et de la vitesse (100 $\mu$s) : enregistrement léger, sans action sur la commande.                                                                              |
| `HORLOGE_DIAG`, `HORLOGE_VIT_DIAG` | Horloges associées aux échantillonnages à 1 ms et 100 $\mu$s, disponibles pour recaler le temps si leurs scopes sont activés.                                                                                |
| `ERREUR_XREF_DIAG`                 | Ancien diagnostic analytique de trajet positif. En 15D1 sa formule conservée n’inverse pas le signe ; sa sortie non raccordée et non enregistrée n’est donc pas utilisée pour évaluer la position du retour. |
|                                    |                                                                                                                                                                                                              |

## SC02 : commande vectorielle FOC

| Repères SIMBA                                       | Rôle et influence sur le fonctionnement                                                                                                                           |
|:----------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                       | Rôle et influence sur le fonctionnement (suite)                                                                                                                   |
| `PARK_ABC_DQ`                                       | Transformation des courants triphasés en $i_d,i_q$ à partir de l’angle électrique (100 $\mu$s).                                                                   |
| `CONSTANTE_1`, `ID_MES`, `IQ_MES`                   | Gain unité multipliant les deux sorties Park ; fournit des points de mesure distincts, sans changer l’amplitude.                                                  |
| `ID_REF`, `ERREUR_ID`, `ERREUR_IQ`                  | Consigne directe nulle ; différences consigne moins mesure sur les axes d et q.                                                                                   |
| `AUTORISATION_PI_D`, `AUTORISATION_PI_Q`            | Produits de l’erreur par ENABLE_PWM ; inhibent l’erreur des PI pendant la précharge.                                                                              |
| `PI_ID`, `PI_IQ`                                    | PI discrets à 100 $\mu$s : $K_{p,d}=0,333620$, $K_{p,q}=0,033362$, $K_{i,d}=K_{i,q}=4,470514$, bornes $\pm$<!-- -->0,35 ; bande passante théorique 300 Hz.        |
| `COMPENSATION_FCEM`, `DECOUPLAGE_D`, `DECOUPLAGE_Q` | Ajout de l’anticipation de FCEM sur q et des termes de couplage croisé selon vitesse et courants mesurés. Limite les composantes normalisées à $\pm$<!-- -->0,35. |
| `COMPOSANTE_ZERO`, `PARK_DQ_ABC`, `PARK_IREF_ABC`   | Composante homopolaire nulle ; transformation inverse des tensions modulantes et, séparément, des références $i_d^*,i_q^*$ en courants triphasés.                 |
| `COMP_TM_U`, `COMP_TM_V`, `COMP_TM_W`               | Ajout d’une correction de signe progressif liée au courant de référence de chaque phase (amplitude 0,04, transition 0,5 A), saturation $\pm$<!-- -->0,95.         |
|                                                     |                                                                                                                                                                   |

## SC03 : modulation PWM et temps morts

| Repères SIMBA                                                                                    | Rôle et influence sur le fonctionnement                                                                              |
|:-------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                                                                    | Rôle et influence sur le fonctionnement (suite)                                                                      |
| `PORTEUSE_PWM`, `COMP_U`, `COMP_V`, `COMP_W`                                                     | Porteuse triangulaire 10 kHz entre $-$<!-- -->1 et +1 ; les comparateurs élaborent la commande haute de chaque bras. |
| `NOT_U`, `NOT_V`, `NOT_W`                                                                        | Inverseurs logiques ; créent la commande basse complémentaire avant insertion des temps morts.                       |
| `ENABLE_PWM`, `ENABLE_U_H`, `ENABLE_U_B`, `ENABLE_V_H`, `ENABLE_V_B`, `ENABLE_W_H`, `ENABLE_W_B` | Échelon d’autorisation 0 à 1 à 4,15 s ; produit logique sur les six voies. PWM bloquée avant cette autorisation.     |
| `DT_U_H`, `DT_U_B`, `DT_V_H`, `DT_V_B`, `DT_W_H`, `DT_W_B`                                       | Retard 2 $\mu$s du front montant (retard nul du front descendant), puis commandes des grilles des six IGBT.          |
|                                                                                                  |                                                                                                                      |

## SC04 : hystérésis du freinage de secours

| Repères SIMBA                                 | Rôle et influence sur le fonctionnement                                                                                                             |
|:----------------------------------------------|:----------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                 | Rôle et influence sur le fonctionnement (suite)                                                                                                     |
| `SEUIL_ON`, `SEUIL_OFF`                       | Constantes 580 V et 575 V fixant les deux seuils.                                                                                                   |
| `COMP_FREIN_ON`, `COMP_FREIN_OFF`, `RS_FREIN` | Comparateurs et bascule RS à 100 $\mu$s. Activation au seuil haut et désactivation au seuil bas ; état mémorisé entre les deux. Q commande T_FREIN. |
|                                               |                                                                                                                                                     |

## SC05 : régulation du DC/DC et raccordement

| Repères SIMBA                                              | Rôle et influence sur le fonctionnement                                                                                                                                                                                  |
|:-----------------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                              | Rôle et influence sur le fonctionnement (suite)                                                                                                                                                                          |
| `DCDC_CMD_ISO`, `DCDC_SEUIL_READY`, `DCDC_READY`           | Conditions de raccordement fondées sur le temps, U_DC et l’écart U_DC$-$U_SC ; comparaison de la commande progressive à 0,99.                                                                                            |
| `DCDC_RESET_ISO`, `DCDC_RS_ISO`, `DCDC_ENABLE_DCDC`        | Échelon reset 1$\rightarrow$<!-- -->0 à 4,005 s ; bascule Q commande K_ISO ; temporisation de 5 ms avant autorisation des commutations.                                                                                  |
| `DCDC_I_REF`                                               | Consigne de courant positive en charge (U_DC \> 570 V), négative en restitution (U_DC \< 567 V), limitée à $\pm$<!-- -->2,5 A. Atténuation charge 295–300 V ; décharge 250–250,5 V et fenêtre de déplacement 4,2–19,2 s. |
| `DCDC_ERREUR_I`, `DCDC_PI_I`                               | Erreur $Enable(I^*-I_L)$ ; PI discret 100 $\mu$s avec $K_p=0,021887$, $K_i=6,987331$, limites $[-0,342478;0,457522]$.                                                                                                    |
| `DCDC_D_CMD`, `DCDC_MOD_PWM`                               | Ajout de $U_{SC}/\max(1,U_{DC})$ au PI avec rapport cyclique 0,1–0,9 ; conversion en modulante normalisée $2D-1$.                                                                                                        |
| `DCDC_PORTEUSE`, `DCDC_COMP_PWM`, `DCDC_NOT_PWM`           | Porteuse 10 kHz, comparaison à la modulante, inversion pour commande complémentaire.                                                                                                                                     |
| `DCDC_ENABLE_H`, `DCDC_ENABLE_B`, `DCDC_DT_H`, `DCDC_DT_B` | Ports ET autorisant les deux voies ; blocs de temps mort 2 $\mu$s, retard uniquement à la montée ; pilotage des deux IGBT.                                                                                               |
|                                                            |                                                                                                                                                                                                                          |

## SC06 : instrumentation et bilan des énergies

| Repères SIMBA                                                    | Rôle et influence sur le fonctionnement                                                                                                                             |
|:-----------------------------------------------------------------|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Repères SIMBA                                                    | Rôle et influence sur le fonctionnement (suite)                                                                                                                     |
| `FIN_P1`, `FIN_P2`, `FIN_P3`, `FIN_P_RESEAU`                     | Trois produits $-10 u_k u_{R,k}$ ; somme des trois puissances réseau, selon la convention de mesure vérifiée en 15C.                                                |
| `FIN_INT_RESEAU`, `FIN_E_RESEAU`                                 | Intègre la puissance réseau signée (constante de temps 1 s, état initial 0) puis copie la sortie toutes les millisecondes en joules.                                |
| `FIN_T`, `FIN_U_BUS`                                             | Horloge du groupe de mesure et copie échantillonnée de la tension du bus à 1 ms.                                                                                    |
| `MES_P_DC_IN`, `MES_P_DC_OUT`                                    | Séparation des puissances positives entrantes et sortantes au port bus DC/DC : $\max(0,\pm U_{DC}I_{bus})$.                                                         |
| `MES_INT_DC_IN`, `MES_INT_DC_OUT`, `MES_E_DC_IN`, `MES_E_DC_OUT` | Intégrateurs continus des échanges bruts et copies échantillonnées à 1 ms en joules.                                                                                |
| `MES_P_DC_PERTE`, `MES_INT_DC_PERTE`, `MES_E_DC_PERTE`           | Calcule, intègre et échantillonne les pertes $0,38I_L^2+I_LU_{iso}$ (résistance série, ESR et port d’isolation). Ne couvre pas toutes les pertes des interrupteurs. |
| `MES_P_MOTEUR`, `MES_INT_MOTEUR`, `MES_E_MOTEUR`                 | Produit $u_{UV}i_U+u_{WV}i_W$ ; intégration de la puissance électrique moteur signée, sortie échantillonnée.                                                        |
| `MES_UN_WATT`, `MES_INT_TEST`, `MES_E_TEST`, `MES_T`             | Signal 1 W, intégration de contrôle et copie à 1 ms ; horloge du groupe. Vérifie le facteur temps de l’intégration ; sans effet sur la puissance.                   |
|                                                                  |                                                                                                                                                                     |

## Configuration de la dernière simulation

La simulation 15D1 utilise un pas fixe de 500 ns pendant 22,2 s, soit 44,4 millions d’intervalles théoriques, avec compression des scopes. Huit signaux seulement ont été enregistrés : la consigne de courant quadrature (IQ_COMP_GRAV), la position (X_CONT_ECH), la vitesse (N_DIAG_ECH), la tension interne du condensateur de stockage (DCDC_C_SC), la consigne de courant du DC/DC (DCDC_I_REF), l’énergie réseau (FIN_E_RESEAU), l’horloge d’énergie (FIN_T) et la tension du bus (FIN_U_BUS). Les sorties de mesure non activées ne permettent pas d’établir des extrema rapides sur cet essai. Les validations de commutation reposent sur les essais dédiés réalisés antérieurement.

# Conclusion générale

L’étude a permis de construire progressivement, sous SIMBA, un modèle d’entraînement d’ascenseur à moteur synchrone à aimants permanents, alimenté par un redresseur triphasé, un bus continu et un onduleur PWM. La commande vectorielle, les régulations de courant, de vitesse et de position, ainsi que les compensations gravitationnelle et inertielle permettent de suivre les déplacements étudiés. Dans le modèle, le hacheur de freinage évacue l’énergie régénérée lorsque la tension du bus dépasse son seuil ; la branche bidirectionnelle à supercondensateurs constitue une alternative à la dissipation en fonctionnement normal, sans supprimer le besoin de freinage de secours.

Sur le trajet générateur 15C, le stockage accumule 1999,54 J, tandis que la résistance de freinage dissipe pratiquement zéro énergie contre 1965,15 J dans la configuration sans stockage. Sur le trajet consommateur 15D, la diminution nette de l’énergie du stockage est de 1987,05 J et le prélèvement réseau observé est réduit de 49,79%. La somme des deux essais indépendants, incluant deux précharges, présente une réduction mesurée de 36,04%, soit 1953,93 J. Les écarts de position finale sont inférieurs à 0,01 mm dans ces simulations.

Ces résultats démontrent l’intérêt du principe sur le scénario numérique étudié. Ils ne valent pas qualification d’un ascenseur réel : la modélisation des pertes, des contraintes et des protections réelles, les variations de charge et l’état énergétique des stockages limitent la transposition des résultats. L’économie calculée se rapporte aux essais décrits et ne constitue ni un rendement global ni une estimation annuelle.

## Références

Voir [Bibliographie](Sources.md).

# Schéma d’origine du design 15D1

La figure correspondante reproduit les éléments et les fils de l’export natif de SIMBA. La géométrie des symboles et trajets des fils est conservée ; les séparateurs décimaux du fichier SVG sont normalisés pour la lecture graphique. La taille et la dispersion du design rendent nécessaire un agrandissement vectoriel pour lire les détails. Les schémas électriques et fonctionnels du corps du rapport explicitent cette structure sans remplacer le design de simulation.

L’archive des sources comprend également l’export SVG original, sa conversion lisible, ainsi que l’inventaire JSON des composants et des nœuds. Les ensembles de connexions ont été vérifiés à partir de la référence plate, sans relancer de simulation. Le fichier du projet SIMBA n’a pas été modifié lors de cet export.

[Schéma SIMBA natif vectoriel](../schema/Schema_Ascenseur_15D1.pdf)

Vue native complète du design 15D1 (173 composants). Le PDF vectoriel de cette figure permet un zoom détaillé. Les lignes bleues représentent les connexions électriques, vertes les signaux de commande et rouges les liaisons mécaniques.
