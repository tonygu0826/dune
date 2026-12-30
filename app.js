'use strict';
const translations = {
  "en": {
    "skip": "Skip to content",
    "navAbout": "About",
    "navExpertise": "Products",
    "getInTouch": "Enquire",
    "enquireShort": "Enquire",
    "heroEyebrow": "ENERGY PRODUCTS & MULTI-BRAND Lubricants",
    "heroTitle": "Energy &",
    "heroTitleItalic": "Lubricants.",
    "heroDescription": "Request a quote for engine oils, industrial Lubricants, greases or energy products.",
    "explore": "Explore products",
    "meetDune": "Get in touch",
    "aboutLabel": "DUNE ENERGY GLOBAL",
    "aboutTitle": "A focused partner.",
    "aboutTitleItalic": "A broader choice.",
    "aboutLead": "DUNE ENERGY GLOBAL supplies energy products and multi-brand Lubricants for automotive, commercial vehicle and industrial applications, with enquiries shaped around your brand preferences, product specifications, quantities and delivery requirements.",
    "contactLabel": "CONTACT",
    "contactTitle": "Let’s talk products.",
    "startConversation": "Start an enquiry",
    "footerTagline": "Energy products. Multi-brand Lubricants.",
    "downloadLogo": "Download our logo",
    "rights": "All rights reserved.",
    "privacy": "Privacy Policy",
    "terms": "Terms of Use",
    "backTop": "Back to top",
    "inquiryTitle": "Your product enquiry.",
    "inquiryDescription": "Tell us the product and quantity you need.",
    "nameLabel": "Name",
    "companyLabel": "Company",
    "emailLabel": "Email",
    "interestLabel": "Product category",
    "messageLabel": "Your requirements",
    "formNote": "At DUNE, we use your details to handle this enquiry and reply to you.",
    "prepareInquiry": "Send enquiry",
    "inquiryReady": "Your enquiry has been submitted.",
    "inquiryReadyBody": "Thank you for contacting DUNE ENERGY GLOBAL.",
    "inquirySending": "Submitting your enquiry…",
    "inquirySendingBody": "Please wait for confirmation.",
    "inquiryUnconfirmed": "Submission not confirmed.",
    "inquirySendError": "Please try again.",
    "inquiryEmailHelp": "You can also copy your enquiry and email it to",
    "noScriptEmail": "Enable JavaScript to use this form, or email us at",
    "inquiryRateLimited": "Please wait a minute before trying again.",
    "inquiryUnavailable": "Online enquiries are temporarily unavailable. Please try again later.",
    "inquiryConflict": "We could not confirm this request. Review the enquiry before trying again.",
    "inquiryInvalid": "Please review the enquiry fields before trying again.",
    "retryInquiry": "Try again",
    "startAnotherInquiry": "Start another enquiry",
    "invalidField": "Please check this field.",
    "copyInquiry": "Copy enquiry",
    "downloadInquiry": "Download .txt",
    "editInquiry": "← Edit enquiry",
    "copySuccess": "Enquiry copied.",
    "copyFailure": "Automatic copying is unavailable. Select the text above or download the .txt file.",
    "menuOpen": "Open menu",
    "menuClose": "Close menu",
    "close": "Close dialog",
    "switchLanguage": "Switch to French",
    "home": "DUNE ENERGY GLOBAL — home",
    "navLabel": "Main navigation",
    "mobileNavLabel": "Mobile navigation",
    "heroAlt": "Clean precision steel gears with a ribbon of amber lubricating oil against a cool industrial background",
    "pageTitle": "Multi-brand Lubricants & energy | DUNE ENERGY GLOBAL",
    "metaDescription": "Request a quote for multi-brand Lubricants or energy products from DUNE ENERGY GLOBAL. Send your specifications, quantity and destination in English or French.",
    "navBrands": "Brands",
    "productsTitle": "Our products.",
    "productsIntro": "Automotive. Commercial. Industrial.",
    "filterAll": "All products",
    "filterAutomotive": "Automotive",
    "filterCommercial": "Commercial",
    "filterIndustrial": "Industrial",
    "filterEnergy": "Energy",
    "filterLabel": "Filter product categories",
    "productCount": "Categories: {n}",
    "productQuote": "Enquire",
    "productsNote": "Availability and specifications confirmed by quotation.",
    "brandsTitle": "Your preferred brands.",
    "brandsBody": "Select a brand to enquire.",
    "brandsNote": "Brand names identify requested products, not authorised distribution. Availability is confirmed by quotation.",
    "brandAsk": "Prepare an enquiry for {brand}",
    "brandLabel": "Brand",
    "referenceLabel": "Product / reference",
    "viscosityLabel": "Viscosity / consistency grade",
    "specificationLabel": "Specification / OEM approval",
    "quantityLabel": "Quantity / packaging",
    "destinationLabel": "Destination",
    "documentsLabel": "Documents",
    "optional": "Optional",
    "brandPlaceholder": "Brand name",
    "referencePlaceholder": "Name or code on the label",
    "viscosityPlaceholder": "SAE 5W-30 / ISO VG 46 / NLGI 2",
    "specificationPlaceholder": "API / ACEA / OEM requirement",
    "quantityPlaceholder": "e.g. 4 × 20 L",
    "destinationPlaceholder": "City, state or province, country",
    "messagePlaceholder": "Product, quantity and delivery requirements",
    "notSpecified": "Not specified",
    "inquiryDocumentTitle": "Product and supply enquiry",
    "product1Title": "Passenger car engine oils",
    "product1Body": "Engine oils matched to vehicle requirements.",
    "product1Tag": "SAE · API / ACEA",
    "product2Title": "Heavy-duty diesel engine oils",
    "product2Body": "For commercial vehicles and off-highway equipment.",
    "product2Tag": "SAE · API / OEM",
    "product3Title": "Industrial Lubricants",
    "product3Body": "Hydraulic, gear and compressor oils.",
    "product3Tag": "ISO VG",
    "product4Title": "Transmission & gear oils",
    "product4Body": "ATF, CVT, DCT and automotive gear oils.",
    "product4Tag": "ATF / MTF · OEM",
    "product5Title": "Lubricating greases",
    "product5Body": "Bearing and multipurpose greases.",
    "product5Tag": "NLGI",
    "product6Title": "Energy products",
    "product6Body": "Enquiries by product, specification and destination.",
    "product6Tag": "GRADE / VOLUME",
    "productListLabel": "Product categories",
    "productScrollPrevious": "Previous product categories",
    "productScrollNext": "Next product categories",
    "brandNoteLabel": "Brand information",
    "moreSpecifications": "Grade, packaging and documents",
    "requiredField": "Please complete this field.",
    "invalidEmail": "Please enter a valid email address.",
    "categoryIndustrial": "INDUSTRIAL",
    "categoryDriveline": "DRIVELINE",
    "categoryGrease": "GREASES",
    "categoryEnergy": "ENERGY",
    "backToWebsite": "Back to website",
    "enquiryPageTitle": "Product enquiry | DUNE ENERGY GLOBAL",
    "enquiryPageDescription": "Send a product and supply enquiry to DUNE ENERGY GLOBAL.",
    "amountLabel": "Quantity and size",
    "packLabel": "Preferred packaging",
    "packNone": "No preference",
    "packPail": "Pail",
    "packDrum": "Drum",
    "packTote": "IBC tote",
    "packCartridge": "Cartridge",
    "packBulk": "Bulk",
    "unknownProduct": "This product link is incomplete. Choose a category and enter the product reference on your label.",
    "quoteNav": "Quote list",
    "multiQuote": "Request a multi-product quote",
    "browseGrades": "Browse the catalogue",
    "listFirst": "Select your first product",
    "listScope": "This tab remembers products, packaging and document choices. Enter quantities and contact details after browsing.",
    "listIntroEmpty": "Choose a product below or compare grades in the catalogue. Add as many products as you need to one request.",
    "listTitle": "Your quote request",
    "listIntro": "Enter a quantity and size for each product. All products share one destination and the same document requests.",
    "listHeading": "Products to quote",
    "listRemove": "Remove",
    "listAdd": "Add another product",
    "listSelect": "Choose a SINOPEC grade",
    "listNote": "Additional notes (optional)",
    "listHint": "Equipment, delivery dates or other requirements",
    "listShared": "Destination and documents",
    "listMissing": "Some product references were not recognised. Check your list before sending.",
    "listQuantity": "Quantity and size",
    "listRemaining": "Characters left for notes",
    "listShorten": "Shorten your notes by this many characters",
    "listComment": "Notes",
    "listEmpty": "Choose at least one product.",
    "openGradeList": "Open the SINOPEC quote list",
    "gradeListHelp": "Choose a grade, then “Add another product”. Set the quantity and packaging for each line."
  },
  "fr": {
    "skip": "Aller au contenu",
    "navAbout": "À propos",
    "navExpertise": "Produits",
    "getInTouch": "Demander un prix",
    "enquireShort": "Demande",
    "heroEyebrow": "ÉNERGIE & LUBRIFIANTS MULTIMARQUES",
    "heroTitle": "Énergie &",
    "heroTitleItalic": "lubrifiants.",
    "heroDescription": "Demandez un devis pour des huiles moteur, des lubrifiants industriels, des graisses ou des produits énergétiques.",
    "explore": "Voir les produits",
    "meetDune": "Nous joindre",
    "aboutLabel": "DUNE ENERGY GLOBAL",
    "aboutTitle": "Un partenaire à l’écoute.",
    "aboutTitleItalic": "Un choix élargi.",
    "aboutLead": "DUNE ENERGY GLOBAL propose des produits énergétiques et des lubrifiants multimarques pour les véhicules légers, les poids lourds et l’industrie. Chaque demande tient compte de vos marques, spécifications, quantités et besoins de livraison.",
    "contactLabel": "CONTACT",
    "contactTitle": "Parlons de vos besoins.",
    "startConversation": "Demander un prix",
    "footerTagline": "Produits énergétiques. Lubrifiants multimarques.",
    "downloadLogo": "Télécharger le logo",
    "rights": "Tous droits réservés.",
    "privacy": "Politique de confidentialité",
    "terms": "Conditions d’utilisation",
    "backTop": "Haut de page",
    "inquiryTitle": "Votre demande de prix.",
    "inquiryDescription": "Précisez le produit et la quantité souhaités.",
    "nameLabel": "Nom",
    "companyLabel": "Entreprise",
    "emailLabel": "Courriel",
    "interestLabel": "Catégorie de produits",
    "messageLabel": "Vos besoins",
    "formNote": "DUNE utilise vos coordonnées pour traiter votre demande et vous répondre.",
    "prepareInquiry": "Envoyer la demande",
    "inquiryReady": "Votre demande a été transmise.",
    "inquiryReadyBody": "Merci d’avoir contacté DUNE ENERGY GLOBAL.",
    "inquirySending": "Transmission de votre demande…",
    "inquirySendingBody": "Veuillez attendre la confirmation.",
    "inquiryUnconfirmed": "Transmission non confirmée.",
    "inquirySendError": "Veuillez réessayer.",
    "inquiryEmailHelp": "Vous pouvez aussi copier votre demande et l’envoyer à",
    "noScriptEmail": "Activez JavaScript pour utiliser ce formulaire ou écrivez-nous à",
    "inquiryRateLimited": "Patientez une minute avant de réessayer.",
    "inquiryUnavailable": "Les demandes en ligne sont temporairement indisponibles. Veuillez réessayer plus tard.",
    "inquiryConflict": "Nous n’avons pas pu confirmer cette demande. Vérifiez son contenu avant de réessayer.",
    "inquiryInvalid": "Veuillez vérifier les champs de votre demande avant de réessayer.",
    "retryInquiry": "Réessayer",
    "startAnotherInquiry": "Nouvelle demande",
    "invalidField": "Veuillez vérifier ce champ.",
    "copyInquiry": "Copier la demande",
    "downloadInquiry": "Télécharger .txt",
    "editInquiry": "← Modifier la demande",
    "copySuccess": "Demande copiée.",
    "copyFailure": "La copie automatique est indisponible. Sélectionnez le texte ci-dessus ou téléchargez le fichier .txt.",
    "menuOpen": "Ouvrir le menu",
    "menuClose": "Fermer le menu",
    "close": "Fermer la fenêtre",
    "switchLanguage": "Passer à l’anglais",
    "home": "DUNE ENERGY GLOBAL — accueil",
    "navLabel": "Navigation principale",
    "mobileNavLabel": "Navigation mobile",
    "heroAlt": "Engrenages en acier de précision et ruban d’huile lubrifiante ambrée sur fond industriel aux tons froids",
    "pageTitle": "Lubrifiants multimarques et énergie | DUNE ENERGY GLOBAL",
    "metaDescription": "Demandez un devis à DUNE ENERGY GLOBAL pour des lubrifiants multimarques ou des produits énergétiques. Précisez la quantité et la destination.",
    "navBrands": "Marques",
    "productsTitle": "Nos produits.",
    "productsIntro": "Automobile. Poids lourds. Industrie.",
    "filterAll": "Tous les produits",
    "filterAutomotive": "Automobile",
    "filterCommercial": "Poids lourds",
    "filterIndustrial": "Industrie",
    "filterEnergy": "Énergie",
    "filterLabel": "Filtrer les catégories de produits",
    "productCount": "Catégories : {n}",
    "productQuote": "Demander un prix",
    "productsNote": "Disponibilité et spécifications confirmées par devis.",
    "brandsTitle": "Vos marques préférées.",
    "brandsBody": "Choisissez une marque pour votre demande.",
    "brandsNote": "Les marques identifient les produits demandés et n’impliquent pas de distribution agréée. Disponibilité confirmée par devis.",
    "brandAsk": "Préparer une demande pour {brand}",
    "brandLabel": "Marque",
    "referenceLabel": "Produit / référence",
    "viscosityLabel": "Grade de viscosité / consistance",
    "specificationLabel": "Norme / homologation",
    "quantityLabel": "Quantité / emballage",
    "destinationLabel": "Destination",
    "documentsLabel": "Documents",
    "optional": "Facultatif",
    "brandPlaceholder": "Nom de la marque",
    "referencePlaceholder": "Nom ou code sur l’étiquette",
    "viscosityPlaceholder": "SAE 5W-30 / ISO VG 46 / NLGI 2",
    "specificationPlaceholder": "API / ACEA / exigence OEM",
    "quantityPlaceholder": "Ex. 4 × 20 L",
    "destinationPlaceholder": "Ville, province ou État, pays",
    "messagePlaceholder": "Produit, quantité et livraison souhaitée",
    "notSpecified": "Non précisé",
    "inquiryDocumentTitle": "Demande de produits et d’approvisionnement",
    "product1Title": "Huiles moteur véhicules légers",
    "product1Body": "Selon les exigences du véhicule.",
    "product1Tag": "SAE · API / ACEA",
    "product2Title": "Huiles moteur poids lourds",
    "product2Body": "Pour véhicules commerciaux et équipements hors route.",
    "product2Tag": "SAE · API / OEM",
    "product3Title": "Lubrifiants industriels",
    "product3Body": "Huiles hydrauliques, pour engrenages et compresseurs.",
    "product3Tag": "ISO VG",
    "product4Title": "Huiles de transmission",
    "product4Body": "ATF, CVT, DCT et huiles d’engrenages automobiles.",
    "product4Tag": "ATF / MTF · OEM",
    "product5Title": "Graisses lubrifiantes",
    "product5Body": "Graisses polyvalentes et pour roulements.",
    "product5Tag": "NLGI",
    "product6Title": "Produits énergétiques",
    "product6Body": "Demandes par produit, spécification et destination.",
    "product6Tag": "SPÉC. / VOLUME",
    "productListLabel": "Catégories de produits",
    "productScrollPrevious": "Catégories précédentes",
    "productScrollNext": "Catégories suivantes",
    "brandNoteLabel": "À propos des marques",
    "moreSpecifications": "Grade, emballage et documents",
    "requiredField": "Veuillez remplir ce champ.",
    "categoryIndustrial": "INDUSTRIE",
    "categoryDriveline": "TRANSMISSION",
    "categoryGrease": "GRAISSES",
    "categoryEnergy": "ÉNERGIE",
    "invalidEmail": "Veuillez saisir une adresse courriel valide.",
    "backToWebsite": "Retour au site",
    "enquiryPageTitle": "Demande de prix | DUNE ENERGY GLOBAL",
    "enquiryPageDescription": "Envoyez une demande de produits et d’approvisionnement à DUNE ENERGY GLOBAL.",
    "amountLabel": "Quantité et format",
    "packLabel": "Emballage souhaité",
    "packNone": "Sans préférence",
    "packPail": "Seau",
    "packDrum": "Fût",
    "packTote": "Conteneur (GRV)",
    "packCartridge": "Cartouche",
    "packBulk": "Vrac",
    "unknownProduct": "Ce lien produit est incomplet. Choisissez une catégorie et indiquez la référence qui figure sur votre étiquette.",
    "quoteNav": "Liste de devis",
    "multiQuote": "Demander un devis pour plusieurs produits",
    "browseGrades": "Parcourir le catalogue",
    "listFirst": "Choisir le premier produit",
    "listScope": "Cet onglet conserve les produits, les formats et les documents choisis. Saisissez les quantités et vos coordonnées à la fin.",
    "listIntroEmpty": "Choisissez un produit ci-dessous ou comparez les grades dans le catalogue. Ajoutez plusieurs produits à une même demande.",
    "listTitle": "Votre demande de devis",
    "listIntro": "Indiquez la quantité et le format de chaque produit. La destination et les documents demandés sont communs à tous les produits.",
    "listHeading": "Produits demandés",
    "listRemove": "Retirer",
    "listAdd": "Ajouter un produit",
    "listSelect": "Choisir un grade SINOPEC",
    "listNote": "Précisions (facultatif)",
    "listHint": "Équipement, dates de livraison ou autres exigences",
    "listShared": "Destination et documents",
    "listMissing": "Certaines références sont inconnues. Vérifiez votre liste avant l’envoi.",
    "listQuantity": "Quantité et format",
    "listRemaining": "Caractères disponibles pour les précisions",
    "listShorten": "Nombre de caractères à retirer des précisions",
    "listComment": "Remarques",
    "listEmpty": "Choisissez au moins un produit.",
    "openGradeList": "Ouvrir la liste de devis SINOPEC",
    "gradeListHelp": "Choisissez un grade, puis « Ajouter un produit ». Indiquez les quantités et les formats ligne par ligne."
  }
};
const enquiryGrades = [
  {
    "category": "commercial",
    "grades": {
      "diesel-10w-30": "SAE 10W-30",
      "diesel-10w-40": "SAE 10W-40",
      "diesel-15w-40": "SAE 15W-40"
    },
    "names": {
      "en": "Heavy-duty diesel engine oil",
      "fr": "Huile moteur diesel pour poids lourds"
    }
  },
  {
    "category": "industrial",
    "grades": {
      "hydraulic-32": "ISO VG 32",
      "hydraulic-46": "ISO VG 46",
      "hydraulic-68": "ISO VG 68"
    },
    "names": {
      "en": "Hydraulic oil",
      "fr": "Huile hydraulique"
    }
  },
  {
    "category": "industrial",
    "grades": {
      "industrial-gear-150": "ISO VG 150",
      "industrial-gear-220": "ISO VG 220",
      "industrial-gear-320": "ISO VG 320"
    },
    "names": {
      "en": "Industrial gear oil",
      "fr": "Huile pour réducteur industriel"
    }
  },
  {
    "category": "passenger",
    "grades": {
      "passenger-0w-20": "SAE 0W-20",
      "passenger-5w-30": "SAE 5W-30",
      "passenger-5w-40": "SAE 5W-40"
    },
    "names": {
      "en": "Passenger car engine oil",
      "fr": "Huile moteur pour véhicule léger"
    }
  },
  {
    "category": "driveline",
    "grades": {
      "axle-75w-90": "SAE 75W-90",
      "axle-80w-90": "SAE 80W-90",
      "axle-85w-140": "SAE 85W-140"
    },
    "names": {
      "en": "Axle and differential oil",
      "fr": "Huile pour pont et différentiel"
    }
  },
  {
    "category": "grease",
    "grades": {
      "grease-0": "NLGI 0",
      "grease-1": "NLGI 1",
      "grease-2": "NLGI 2"
    },
    "names": {
      "en": "Lubricating grease",
      "fr": "Graisse lubrifiante"
    }
  },
  {
    "category": "industrial",
    "grades": {
      "hvi-32": "ISO VG 32",
      "hvi-46": "ISO VG 46"
    },
    "names": {
      "en": "Low-temperature hydraulic oil (L-HV)",
      "fr": "Huile hydraulique basse température (L-HV)"
    }
  },
  {
    "category": "driveline",
    "grades": {
      "transmission-10w": "SAE 10W",
      "transmission-30": "SAE 30",
      "transmission-50": "SAE 50",
      "transmission-60": "SAE 60"
    },
    "names": {
      "en": "Off-highway transmission fluid (TO-4)",
      "fr": "Huile de transmission hors route (TO-4)"
    }
  }
];
const enquiryTopics = {
  "maintenance": {
    "category": "industrial",
    "en": {
      "label": "Request both products",
      "reference": "Compressor oil and grease",
      "hint": "Use one line for each product. Include its specification, quantity and pack size, then add the delivery destination."
    },
    "fr": {
      "label": "Demander un devis pour les deux produits",
      "reference": "Huile pour compresseur et graisse",
      "hint": "Une ligne par produit avec sa spécification, la quantité et le format. Ajoutez ensuite la destination."
    }
  },
  "compressor": {
    "category": "industrial",
    "en": {
      "label": "Enquire about air compressor oil",
      "reference": "Air compressor oil",
      "hint": "Compressor make and model, oil specification from the manual, current oil and quantity"
    },
    "fr": {
      "label": "Demander une huile pour compresseur d’air",
      "reference": "Huile pour compresseur d’air",
      "hint": "Marque et modèle du compresseur, spécification du manuel, huile en service et quantité"
    }
  },
  "cvt": {
    "category": "driveline",
    "en": {
      "label": "Enquire about CVT fluid",
      "reference": "CVT fluid",
      "hint": "Vehicle year, make and model, CVT code, exact fluid specification and quantity"
    },
    "fr": {
      "label": "Demander un fluide CVT",
      "reference": "Fluide pour transmission à variation continue (CVT)",
      "hint": "Année, marque et modèle du véhicule, code de la boîte CVT, spécification exacte du fluide et quantité"
    }
  },
  "dct": {
    "category": "driveline",
    "en": {
      "label": "Enquire about DCT fluid",
      "reference": "Dual-clutch transmission fluid (DCT)",
      "hint": "Vehicle year, make and model, DCT code, exact fluid specification and quantity"
    },
    "fr": {
      "label": "Demander un fluide DCT",
      "reference": "Fluide pour boîte à double embrayage (DCT)",
      "hint": "Année, marque et modèle du véhicule, code de la boîte DCT, spécification exacte du fluide et quantité"
    }
  },
  "bulk-engine": {
    "category": "passenger",
    "pack": "bulk",
    "en": {
      "label": "Request bulk engine oil",
      "reference": "Passenger car engine oil",
      "hint": "List the SAE grade, performance specification and volume per delivery for each oil."
    },
    "fr": {
      "label": "Demander une huile moteur en vrac",
      "reference": "Huile moteur pour véhicule léger",
      "hint": "Pour chaque huile, indiquez le grade SAE, la norme de performance et le volume par livraison."
    }
  },
  "central-grease": {
    "category": "grease",
    "en": {
      "label": "Enquire about central lubrication grease",
      "reference": "Grease for a central lubrication system",
      "hint": "Pump model, specified NLGI grade, lowest line temperature, grease in use and quantity"
    },
    "fr": {
      "label": "Demander une graisse pour graissage centralisé",
      "reference": "Graisse pour système de graissage centralisé",
      "hint": "Modèle de pompe, grade NLGI prescrit, température minimale des conduites, graisse en service et quantité"
    }
  }
};
const productChoices = [
  {
    "slug": "tulux-t700-10w-30",
    "category": "commercial",
    "reference": "TULUX T700 E11/CK-4 10W-30",
    "grade": "SAE 10W-30",
    "standard": "API CK-4 · ACEA E11",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "tulux-t700-15w-40",
    "category": "commercial",
    "reference": "TULUX T700 E11/CK-4 15W-40",
    "grade": "SAE 15W-40",
    "standard": "API CK-4 · ACEA E11",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "aw-32",
    "category": "industrial",
    "reference": "AW 32 (L-HM)",
    "grade": "ISO VG 32",
    "standard": "ISO 11158 L-HM · DIN 51524-2",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "aw-46",
    "category": "industrial",
    "reference": "AW 46 (L-HM)",
    "grade": "ISO VG 46",
    "standard": "ISO 11158 L-HM · DIN 51524-2",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "aw-68",
    "category": "industrial",
    "reference": "AW 68 (L-HM)",
    "grade": "ISO VG 68",
    "standard": "ISO 11158 L-HM · DIN 51524-2",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "l-hv-32",
    "category": "industrial",
    "reference": "L-HV 32",
    "grade": "ISO VG 32",
    "standard": "ISO 11158 L-HV · DIN 51524-3",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "l-hv-46",
    "category": "industrial",
    "reference": "L-HV 46",
    "grade": "ISO VG 46",
    "standard": "ISO 11158 L-HV · DIN 51524-3",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "l-ckd-150",
    "category": "industrial",
    "reference": "L-CKD 150",
    "grade": "ISO VG 150",
    "standard": "ISO 12925-1 CKD · DIN 51517-3",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "l-ckd-220",
    "category": "industrial",
    "reference": "L-CKD 220",
    "grade": "ISO VG 220",
    "standard": "ISO 12925-1 CKD · DIN 51517-3",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "l-ckd-320",
    "category": "industrial",
    "reference": "L-CKD 320",
    "grade": "ISO VG 320",
    "standard": "ISO 12925-1 CKD · DIN 51517-3",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "ep-lithium-0",
    "category": "grease",
    "reference": "EP Lithium NLGI 0",
    "grade": "NLGI 0",
    "standard": "Q/SH303 243-2004",
    "packs": [
      "pail",
      "drum",
      "cartridge"
    ]
  },
  {
    "slug": "ep-lithium-1",
    "category": "grease",
    "reference": "EP Lithium NLGI 1",
    "grade": "NLGI 1",
    "standard": "Q/SH303 243-2004",
    "packs": [
      "pail",
      "drum",
      "cartridge"
    ]
  },
  {
    "slug": "ep-lithium-2",
    "category": "grease",
    "reference": "EP Lithium NLGI 2",
    "grade": "NLGI 2",
    "standard": "Q/SH303 243-2004",
    "packs": [
      "pail",
      "drum",
      "cartridge"
    ]
  },
  {
    "slug": "to-4-10w",
    "category": "driveline",
    "reference": "TO-4 SAE 10W",
    "grade": "SAE 10W",
    "standard": "Caterpillar TO-4",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "to-4-30",
    "category": "driveline",
    "reference": "TO-4 SAE 30",
    "grade": "SAE 30",
    "standard": "Caterpillar TO-4",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "to-4-50",
    "category": "driveline",
    "reference": "TO-4 SAE 50",
    "grade": "SAE 50",
    "standard": "Caterpillar TO-4",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  },
  {
    "slug": "to-4-60",
    "category": "driveline",
    "reference": "TO-4 SAE 60",
    "grade": "SAE 60",
    "standard": "Caterpillar TO-4",
    "packs": [
      "pail",
      "drum",
      "tote",
      "bulk"
    ]
  }
];

let language = document.documentElement.lang === 'fr' ? 'fr' : 'en';
const pageParameters = window.duneQuote?.query || new URLSearchParams(window.location.search);
const requestedLanguage = pageParameters.get('lang');

const form = document.querySelector('#inquiry-form');
const result = document.querySelector('#inquiry-result');
const preview = document.querySelector('#inquiry-preview');
const status = document.querySelector('#copy-status');
let inquiryText = '';
let writeQuoteList = null;
const sendInquiryButton = document.querySelector('#send-inquiry');
const inquiryResultTitle = document.querySelector('#inquiry-result-title');
const inquiryResultBody = document.querySelector('#inquiry-result-body');
const formSubmitButton = form?.querySelector('[type="submit"]');
let inquiryPhase = 'idle';
let inquiryGeneration = 0;
let inquiryError = '';
let requestInFlight = false;
let activeRequest = null;
let activeRequestSignature = '';

function updateInquiryState() {
  if (!form) return;
  const t = translations[language];
  const pending = inquiryPhase === 'sending';
  const accepted = inquiryPhase === 'accepted';
  const errorKeys = { rate_limited: 'inquiryRateLimited', service_unavailable: 'inquiryUnavailable', request_conflict: 'inquiryConflict', validation_error: 'inquiryInvalid' };
  inquiryResultTitle.textContent = t[pending ? 'inquirySending' : accepted ? 'inquiryReady' : 'inquiryUnconfirmed'];
  inquiryResultBody.textContent = t[pending ? 'inquirySendingBody' : accepted ? 'inquiryReadyBody' : errorKeys[inquiryError] || 'inquirySendError'];
  result.dataset.state = inquiryPhase;
  result.dataset.attempt = String(inquiryGeneration);
  document.querySelector('#inquiry-email-help').hidden = inquiryPhase !== 'error';
  result.setAttribute('aria-busy', String(pending));
  formSubmitButton.disabled = requestInFlight;
  sendInquiryButton.hidden = accepted || inquiryError === 'validation_error' || inquiryError === 'request_conflict';
  sendInquiryButton.disabled = requestInFlight;
  sendInquiryButton.textContent = t[pending ? 'inquirySending' : 'retryInquiry'];
  for (const button of result.querySelectorAll('button:not(#send-inquiry)')) button.disabled = requestInFlight;
  document.querySelector('#edit-inquiry').textContent = t[accepted ? 'startAnotherInquiry' : 'editInquiry'];
}

function createInquiryRequestId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = [...bytes].map(value => value.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function enquiryData() {
  const data = new FormData(form);
  // The mail service and text export share one quantity / packaging field.
  const quantity = String(data.get('quantity') || '').trim();
  data.set('quantity', [quantity, data.get('packaging')].filter(Boolean).join(' · '));
  if (writeQuoteList) writeQuoteList(data);
  return data;
}

function prepareInquiryRequest() {
  const data = enquiryData();
  const fields = ['name', 'company', 'email', 'interest', 'preferredBrand', 'productReference', 'message', 'viscosity', 'specification', 'quantity', 'destination', 'website'];
  const payload = Object.fromEntries(fields.map(name => [name, String(data.get(name) || '').trim()]));
  payload.language = language;
  payload.documents = data.getAll('documents');
  const signature = JSON.stringify(payload);
  if (!activeRequest || signature !== activeRequestSignature) {
    activeRequest = { ...payload, requestId: createInquiryRequestId() };
    inquiryGeneration++;
    activeRequestSignature = signature;
  }
}

function getInquiryEndpoint() {
  const configured = document.querySelector('meta[name="dune-enquiry-endpoint"]')?.content;
  // Only the exact public API route may receive the form, even on a mirrored page.
  return configured === 'https://energydune.com/api/enquiries' ? configured : null;
}

async function submitInquiry() {
  if (requestInFlight || !activeRequest) return;
  requestInFlight = true;
  inquiryPhase = 'sending';
  inquiryError = '';
  updateInquiryState();
  const endpoint = getInquiryEndpoint();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    if (!endpoint) {
      inquiryError = 'service_unavailable';
      throw new Error('Enquiry endpoint is not configured');
    }
    const response = await fetch(endpoint, {
      method: 'POST',
      mode: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(activeRequest),
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: controller.signal,
    });
    const payload = await response.json();
    if (response.status !== 202 || payload.status !== 'accepted' || payload.requestId !== activeRequest.requestId) {
      inquiryError = response.status === 429 ? 'rate_limited' : response.status === 503 ? 'service_unavailable' : typeof payload.code === 'string' ? payload.code : '';
      if (payload.code === 'validation_error' && Array.isArray(payload.fieldErrors)) {
        for (const error of payload.fieldErrors) {
          const input = form.elements.namedItem(error.field);
          if (input && typeof input.setCustomValidity === 'function') {
            input.setCustomValidity(translations[language][error.code === 'required' ? 'requiredField' : error.field === 'email' ? 'invalidEmail' : 'invalidField']);
          }
        }
      }
      throw new Error('Enquiry submission was not confirmed');
    }
    inquiryPhase = 'accepted';
    if (writeQuoteList) {
      // Clear only an accepted multi-product request. A failed attempt or
      // an independent single-product enquiry leaves the list intact.
      duneQuote.save([]);
      history.replaceState(null, '', language === 'fr' ? '/fr/mail/' : '/mail/');
      document.querySelector('[data-language-link]').href = language === 'fr' ? '/mail/' : '/fr/mail/';
    }
  } catch {
    inquiryPhase = 'error';
  } finally {
    clearTimeout(timer);
    requestInFlight = false;
    updateInquiryState();
    inquiryResultTitle.focus();
  }
}

function formatInquiry() {
  const data = enquiryData();
  const t = translations[language];
  const fields = [['name', 'nameLabel'], ['company', 'companyLabel'], ['email', 'emailLabel'], ['interest', 'interestLabel'], ['preferredBrand', 'brandLabel'], ['productReference', 'referenceLabel'], ['viscosity', 'viscosityLabel'], ['specification', 'specificationLabel'], ['quantity', 'quantityLabel'], ['destination', 'destinationLabel'], ['documents', 'documentsLabel']];
  const lines = fields.map(([name, label]) => {
    let value = name === 'interest' ? form.elements.interest.selectedOptions[0].textContent : name === 'documents' ? data.getAll(name).join(', ') : String(data.get(name) || '').trim();
    return `${t[label]}: ${value || t.notSpecified}`;
  });
  return `DUNE ENERGY GLOBAL\n${t.inquiryDocumentTitle}\n\n${lines.join('\n')}\n\n${t.messageLabel}:\n${String(data.get('message') || '').trim()}`;
}
let activeFilter = 'all';
const productList = document.querySelector('#product-list');
const productScrollControls = document.querySelector('.product-scroll-controls');
const productScrollButtons = [...document.querySelectorAll('[data-scroll-products]')];
function updateProductScrollControls() {
  if (!productList) return;
  const maxScroll = productList.scrollWidth - productList.clientWidth;
  productScrollControls.hidden = maxScroll <= 2;
  productScrollButtons[0].disabled = productList.scrollLeft <= 1;
  productScrollButtons[1].disabled = productList.scrollLeft >= maxScroll - 2;
}
productScrollButtons.forEach(button => button.addEventListener('click', () => {
  const card = productList.querySelector('[data-product]:not([hidden])');
  if (!card) return;
  productList.scrollBy({
    left: Number(button.dataset.scrollProducts) * card.getBoundingClientRect().width,
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
  });
}));
productList?.addEventListener('scroll', updateProductScrollControls, { passive: true });
productList?.addEventListener('focusin', event => {
  const card = event.target.closest('[data-product]');
  if (card && event.target.matches(':focus-visible')) {
    card.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'auto' });
  }
});
window.addEventListener('resize', updateProductScrollControls);
function updateProductFilter(nextFilter = activeFilter) {
  if (!productList) return;
  activeFilter = nextFilter;
  let count = 0;
  document.querySelectorAll('[data-product]').forEach(card => {
    card.hidden = nextFilter !== 'all' && !card.dataset.groups.split(' ').includes(nextFilter);
    if (!card.hidden) count++;
  });
  document.querySelectorAll('[data-filter]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === nextFilter)));
  document.querySelector('.product-count').textContent = translations[language].productCount.replace('{n}', count);
  productList.scrollLeft = 0;
  updateProductScrollControls();
}
function setLanguage(nextLanguage) {
  language = nextLanguage === 'fr' ? 'fr' : 'en';
  const t = translations[language];
  document.documentElement.lang = language;
  document.title = t[form ? 'enquiryPageTitle' : 'pageTitle'];
  document.querySelector('meta[name="description"]').content = t[form ? 'enquiryPageDescription' : 'metaDescription'];
  document.querySelector('meta[property="og:title"]').content = document.title;
  document.querySelector('meta[property="og:description"]').content = t[form ? 'enquiryPageDescription' : 'metaDescription'];
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t[el.dataset.i18n]; });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t[el.dataset.i18nPlaceholder]);
  document.querySelector('.filter-group')?.setAttribute('aria-label', t.filterLabel);
  productList?.setAttribute('aria-label', t.productListLabel);
  productScrollButtons[0]?.setAttribute('aria-label', t.productScrollPrevious);
  productScrollButtons[1]?.setAttribute('aria-label', t.productScrollNext);
  document.querySelectorAll('[data-brand]').forEach(el => el.setAttribute('aria-label', t.brandAsk.replace('{brand}', el.dataset.brand)));
  document.querySelectorAll('[data-legal-page]').forEach(link => link.setAttribute('href', `/${link.dataset.legalPage}${language === 'fr' ? '-fr' : ''}.html`));
  updateProductFilter();
  document.querySelector('.language-current').textContent = language === 'fr' ? 'FR' : 'EN';
  document.querySelector('.language-next').textContent = language === 'fr' ? 'EN' : 'FR';
  document.querySelector('.language-switch').setAttribute('aria-label', t.switchLanguage);
  document.querySelectorAll('.brand').forEach(el => el.setAttribute('aria-label', t.home));
  document.querySelector('.desktop-nav')?.setAttribute('aria-label', t.navLabel);
  const heroImage = document.querySelector('.hero-image');
  if (heroImage) heroImage.alt = t.heroAlt;
  document.querySelector('.hero-scroll')?.setAttribute('aria-label', t.explore);
  document.querySelectorAll('[data-inquiry]').forEach(link => {
    const target = new URL(language === 'fr' ? '/fr/mail/' : '/mail/', window.location.origin);
    if (link.dataset.category) target.searchParams.set('category', link.dataset.category);
    if (link.dataset.brand) target.searchParams.set('brand', link.dataset.brand);
    link.href = target.pathname + target.search;
  });
  document.querySelectorAll('[data-home-link]').forEach(link => { link.href = language === 'fr' ? '/fr/' : '/'; });
  if (form) {
    status.textContent = '';
    form.querySelectorAll('input, textarea, select').forEach(input => input.setCustomValidity(''));
    if (!result.hidden) { inquiryText = formatInquiry(); preview.textContent = inquiryText; }
  }
  updateInquiryState();
}
document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => updateProductFilter(button.dataset.filter)));
function redirectLegacyRoute() {
  const nextLanguage = requestedLanguage === 'en' || requestedLanguage === 'fr' ? requestedLanguage : language;
  const mailRoute = Boolean(form) || window.location.hash === '#mail';
  if (window.location.hash !== '#mail' && nextLanguage === language && !pageParameters.has('lang')) return;
  const target = new URL(mailRoute ? (nextLanguage === 'fr' ? '/fr/mail/' : '/mail/') : (nextLanguage === 'fr' ? '/fr/' : '/'), window.location.origin);
  target.search = window.location.search;
  target.searchParams.delete('lang');
  if (window.location.hash !== '#mail') target.hash = window.location.hash;
  if (target.href !== window.location.href) window.location.replace(target.href);
}
window.addEventListener('hashchange', redirectLegacyRoute);

function enableDraftSwitch(link, refresh, isFinished) {
  // Switch the draft in memory. Never put buyer-entered text in a URL or browser storage.
  link.addEventListener('click', event => {
    if (isFinished() || !result.hidden || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const next = language === 'fr' ? 'en' : 'fr';
    const selections = [...form.querySelectorAll('select')].map(el => [el, el.selectedIndex]);
    history.replaceState(null, '', link.href);
    setLanguage(next);
    for (const [el, index] of selections) el.selectedIndex = index;
    refresh();
    window.duneQuote?.paint();
    const canonical = document.querySelector('link[rel="alternate"][hreflang="' + next + '"]').href;
    document.querySelector('link[rel="canonical"]').href = canonical;
    document.querySelector('meta[property="og:url"]').content = canonical;
    document.querySelector('meta[name="twitter:title"]').content = document.title;
    document.querySelector('meta[name="twitter:description"]').content = translations[next].enquiryPageDescription;
    document.querySelector('meta[property="og:locale"]').content = next === 'fr' ? 'fr_FR' : 'en_US';
    document.querySelector('meta[property="og:locale:alternate"]').content = next === 'fr' ? 'en_US' : 'fr_FR';
    const schema = document.querySelector('script[type="application/ld+json"]');
    const data = JSON.parse(schema.textContent);
    const contact = data['@graph'].find(node => node['@type'] === 'ContactPage');
    Object.assign(contact, { '@id': canonical + '#webpage', url: canonical, inLanguage: next,
      name: document.title, description: translations[next].enquiryPageDescription });
    schema.textContent = JSON.stringify(data);
  });
}

// Product slugs are public. Amounts, notes and contact details stay in the form.
function initQuoteList() {
  const section = form.querySelector('[data-quote-list]');
  const lines = section.querySelector('[data-lines]');
  const add = section.querySelector('[data-add-product]');
  const { interest, message, packaging } = form.elements;
  const link = document.querySelector('[data-language-link]');
  const docs = [...form.querySelectorAll('[name=documents]')];
  const choices = new Map(productChoices.map(p => [p.slug, p]));
  const requested = pageParameters.getAll('items').flatMap(value => value.split(',')).filter(Boolean);
  const url = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const fields = [
    ['.mail-heading h1', 'listTitle'], ['.mail-description', 'listIntro'],
    ['[data-i18n="messageLabel"]', 'listNote'], ['.inquiry-specs summary', 'listShared']
  ].map(([selector, key]) => {
    const el = document.querySelector(selector);
    return { el, key, original: el.dataset.i18n };
  });
  const current = () => [...lines.children];
  const limit = document.querySelector('#message-limit');
  const details = form.querySelector('.inquiry-specs');

  function layout(active) {
    section.hidden = !active;
    form.classList.toggle('list-active', active);
    form.querySelectorAll('[data-single]').forEach(el => { el.hidden = active; });
    for (const { el, key, original } of fields) {
      el.dataset.i18n = active ? key : original;
      el.textContent = translations[language][el.dataset.i18n];
    }
    interest.required = !active;
    message.required = !active;
    limit.hidden = !active;
    message.setCustomValidity('');
    message.dataset.i18nPlaceholder = active ? 'listHint' : 'messagePlaceholder';
    message.placeholder = translations[language][message.dataset.i18nPlaceholder];
    details.open = active;
  }

  function storeSelection() {
    const rows = current();
    const packs = Object.fromEntries(rows.map(row => [row.dataset.line, row.querySelector('[data-packaging]').value]));
    const checked = code => docs.some(box => box.value === code && box.checked);
    duneQuote.save(rows.map(row => row.dataset.line), { packs, pds: checked('TDS / PDS'), sds: checked('SDS') });
  }

  function update() {
    const t = translations[language];
    const rows = current();
    const picked = rows.map(row => row.dataset.line);
    const first = choices.get(picked[0]);
    // The category belongs to the first row. A hidden, empty required select
    // must not block validation of the visible product picker.
    section.querySelector('[data-selection-note]').hidden = !first || !duneQuote.canSave;
    interest.required = !!first;
    interest.value = first?.category || '';
    const intro = document.querySelector('.mail-description');
    intro.dataset.i18n = first ? 'listIntro' : 'listIntroEmpty';
    intro.textContent = t[intro.dataset.i18n];
    const prompt = add.closest('label').querySelector('span');
    prompt.dataset.i18n = first ? 'listAdd' : 'listFirst';
    prompt.textContent = t[prompt.dataset.i18n];
    for (const row of rows) {
      const p = choices.get(row.dataset.line);
      const sheet = row.querySelector('[data-line-sheet]');
      sheet.href = '/documents/sinopec/' + p.slug + '-' + language + '.pdf';
      sheet.setAttribute('aria-label', 'PDF · ' + p.reference + ' · ' + language.toUpperCase());
      const remove = row.querySelector('[data-remove]');
      remove.textContent = t.listRemove;
      remove.setAttribute('aria-label', t.listRemove + ' ' + p.reference);
      row.querySelector('[data-amount]').placeholder = t.quantityPlaceholder;
    }
    add.replaceChildren(new Option(t.listSelect, ''));
    for (const p of productChoices) {
      if (!picked.includes(p.slug)) add.add(new Option(p.reference, p.slug));
    }
    add.closest('label').hidden = picked.length === choices.size;
    add.required = !rows.length;
    add.setCustomValidity(rows.length ? '' : t.listEmpty);
    const params = new URLSearchParams({ items: picked.join(',') });
    const other = language === 'fr' ? 'en' : 'fr';
    link.lang = link.hreflang = other;
    link.href = url(other) + '#' + params;
    history.replaceState(null, '', url(language) + '#' + params);
    storeSelection();
    checkLength();
  }

  function append(id, initialPack = '') {
    if (!choices.has(id) || current().some(row => row.dataset.line === id)) return;
    const p = choices.get(id);
    const row = document.querySelector('#quote-line').content.firstElementChild.cloneNode(true);
    row.dataset.line = id;
    row.querySelector('legend').textContent = 'SINOPEC ' + p.reference;
    row.querySelector('.line-spec span').textContent = p.grade + ' · ' + p.standard;
    for (const el of row.querySelectorAll('[data-i18n]')) el.textContent = translations[language][el.dataset.i18n];
    const pack = row.querySelector('[data-packaging]');
    for (const opt of packaging.options) {
      if (opt.value && !p.packs.includes(opt.dataset.pack)) continue;
      const option = opt.cloneNode(true);
      option.value = opt.dataset.pack || '';
      pack.add(option);
    }
    if ([...pack.options].some(o => o.value === initialPack)) pack.value = initialPack;
    const amount = row.querySelector('[data-amount]');
    amount.addEventListener('input', () => { amount.setCustomValidity(''); });
    row.querySelector('[data-remove]').addEventListener('click', () => {
      const next = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      update();
      (next?.querySelector('[data-amount]') || add).focus();
    });
    lines.append(row);
    return amount;
  }

  // The Worker has one set of top-level product fields. Keep them specific to
  // the first row, and include the full itemised request in the shared message.
  function serialize(data) {
    const t = translations[language];
    const rows = current();
    const text = rows.map((row, index) => {
      const p = choices.get(row.dataset.line);
      const amount = row.querySelector('[data-amount]').value.trim();
      const pack = row.querySelector('[data-packaging]').selectedOptions[0];
      const qty = [amount, pack.value ? pack.textContent : ''].filter(Boolean).join(' · ');
      if (data && index === 0) {
        data.set('interest', p.category);
        data.set('preferredBrand', 'SINOPEC');
        data.set('productReference', p.reference + (rows.length > 1 ? ' (1/' + rows.length + ')' : ''));
        data.set('viscosity', p.grade);
        data.set('specification', p.standard);
        data.set('quantity', qty);
      }
      return (index + 1) + '. SINOPEC ' + p.reference + ' | ' + p.grade + ' | ' + p.standard + '\n   ' + qty;
    });
    const notes = message.value.trim();
    const summary = t.listHeading + ' (' + rows.length + ')\n' + text.join('\n');
    const withNotes = summary + '\n\n' + t.listComment + '\n' + notes;
    if (data) data.set('message', notes ? withNotes : summary);
    return message.maxLength - withNotes.length;
  }

  // Count the actual translated rows, packaging and notes against the Worker's limit.
  // Editing a quantity or changing language must never truncate an existing draft.
  function checkLength() {
    if (section.hidden) return;
    const remaining = serialize();
    const t = translations[language];
    const label = remaining < 0 ? t.listShorten : t.listRemaining;
    limit.textContent = label + ' · ' + Math.abs(remaining);
    message.setCustomValidity(remaining < 0 ? limit.textContent : '');
  }
  // Also validate restored or autofilled values before the main submit handler.
  form.addEventListener('submit', event => {
    checkLength();
    if (!message.reportValidity()) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);
  form.addEventListener('input', checkLength);
  form.addEventListener('change', checkLength);
  layout(true);
  section.querySelector('[data-invalid-list]').hidden = requested.every(id => choices.has(id));
  function restoreList(initial) {
    const saved = duneQuote.current;
    const old = new Map(current().map(row => [row.dataset.line, row]));
    for (const [id, row] of old) if (!saved.ids.includes(id)) row.remove();
    saved.ids.forEach((id, index) => {
      if (old.has(id)) lines.append(old.get(id));
      else append(id);
      const select = lines.lastElementChild.querySelector('[data-packaging]');
      const code = (initial && !index && pageParameters.get('pack')) || saved.packs[id] || '';
      select.value = [...select.options].some(opt => opt.value === code) ? code : '';
    });
    for (const box of docs) {
      const key = box.value === 'SDS' ? 'sds' : 'pds';
      box.checked = saved[key] || (initial && pageParameters.get(key) === '1');
    }
    update();
  }
  for (const box of docs) box.addEventListener('change', () => { if (writeQuoteList) storeSelection(); });
  lines.addEventListener('change', event => {
    if (event.target.matches('[data-packaging]')) storeSelection();
  });
  duneQuote.onRestore(() => {
    if (writeQuoteList && result.hidden) restoreList(false);
  });
  add.addEventListener('change', () => {
    const input = append(add.value);
    update();
    input?.focus();
  });
  restoreList(true);
  writeQuoteList = serialize;
  enableDraftSwitch(link, update, () => !writeQuoteList);
  form.addEventListener('reset', () => {
    writeQuoteList = null;
    lines.replaceChildren();
    add.required = false;
    add.setCustomValidity('');
    layout(false);
    window.duneQuote?.paint();
    history.replaceState(null, '', url(language));
    link.href = url(language === 'fr' ? 'en' : 'fr');
  }, { once: true });
}

function initProductEnquiry() {
  const { interest, productReference, preferredBrand, viscosity, packaging } = form.elements;
  const item = productChoices.find(p => p.slug === pageParameters.get('item'));
  const link = document.querySelector('[data-language-link]');
  const intro = document.querySelector('.mail-description');
  const base = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const other = () => language === 'fr' ? 'en' : 'fr';
  const documents = [...form.querySelectorAll('input[name="documents"]')];
  function filterPackaging(active) {
    for (const opt of packaging.options) {
      const unavailable = active && opt.dataset.pack && !item.packs.includes(opt.dataset.pack);
      opt.hidden = opt.disabled = Boolean(unavailable);
    }
  }
  const cleanLink = () => {
    filterPackaging(false);
    link.href = base(other());
    history.replaceState(null, '', base(language));
    intro.textContent = translations[language].inquiryDescription;
  };
  form.addEventListener('reset', cleanLink);
  // Product pages send a single, immutable item identifier. Do not merge conflicting presets.
  if (!item || pageParameters.getAll('item').length !== 1 || pageParameters.has('preset')
      || (pageParameters.has('category') && pageParameters.get('category') !== item.category)
      || (pageParameters.has('brand') && pageParameters.get('brand') !== 'SINOPEC')) {
    interest.selectedIndex = -1;
    intro.textContent = translations[language].unknownProduct;
    return;
  }
  const defaults = { productReference: item.reference, preferredBrand: 'SINOPEC',
                     viscosity: item.grade, specification: item.standard };
  interest.value = item.category;
  for (const [key, value] of Object.entries(defaults)) form.elements[key].value = value;
  filterPackaging(true);
  const pack = [...packaging.options].find(option => !option.disabled && option.dataset.pack === pageParameters.get('pack'));
  if (pack) pack.selected = true;
  for (const box of documents) box.checked = pageParameters.get(box.value === 'SDS' ? 'sds' : 'pds') === '1';
  form.querySelector('.inquiry-specs').open = true;

  let selected = true;
  let finished = false;
  function syncProductLinks() {
    if (finished) return;
    link.lang = link.hreflang = other();
    if (!selected) {
      link.href = base(other()) + '?category=' + interest.value;
      return;
    }
    const choices = new URLSearchParams();
    const code = packaging.selectedOptions[0]?.dataset.pack;
    if (code) choices.set('pack', code);
    for (const box of documents) {
      if (box.checked) choices.set(box.value === 'SDS' ? 'sds' : 'pds', '1');
    }
    const back = document.createElement('a');
    back.href = (language === 'fr' ? '/fr' : '') + '/products/sinopec/' + item.slug + '/'
      + (choices.size ? '#' + choices : '');
    back.textContent = 'SINOPEC ' + item.reference;
    back.className = 'text-link';
    intro.replaceChildren(back);
    choices.set('item', item.slug);
    link.href = duneQuote.carry(base(other()) + '#' + choices);
  }
  syncProductLinks();
  packaging.addEventListener('change', syncProductLinks);
  for (const box of documents) box.addEventListener('change', syncProductLinks);

  enableDraftSwitch(link, syncProductLinks, () => finished);

  // Remove only untouched defaults when an edit makes the selected reference obsolete.
  function detachProduct(keys) {
    if (finished) return;
    for (const key of keys) {
      if (form.elements[key].value === defaults[key]) form.elements[key].value = '';
    }
    selected = false;
    cleanLink();
    syncProductLinks();
  }
  interest.addEventListener('change', () => detachProduct(Object.keys(defaults)));
  preferredBrand.addEventListener('change', () => detachProduct(['productReference', 'specification']));
  viscosity.addEventListener('change', () => detachProduct(['productReference']));
  productReference.addEventListener('change', () => detachProduct([]));
  form.addEventListener('reset', () => { finished = true; });
}

function initOrdinaryEnquiry(params) {
  const { interest, preferredBrand, productReference, viscosity, packaging } = form.elements;
  const link = document.querySelector('[data-language-link]');
  const intro = document.querySelector('.mail-description');
  const base = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const single = key => params.getAll(key).length === 1 ? params.get(key) : '';
  let category = single('category');
  if (![...interest.options].some(opt => opt.value === category)) category = '';
  if (category) interest.value = category;
  const preset = single('preset');
  const topicId = single('topic');
  let group = !params.has('topic') && enquiryGrades.find(item =>
    item.category === category && Object.hasOwn(item.grades, preset));
  const candidate = Object.hasOwn(enquiryTopics, topicId) && enquiryTopics[topicId];
  let topic = !params.has('preset') && candidate && candidate.category === category && candidate;
  let brand = single('brand');
  if (brand) {
    preferredBrand.value = brand.slice(0, 254);
    if (!category) interest.selectedIndex = -1;
  }

  // Only fixed public presets can travel in a link. All buyer edits stay in the form.
  function syncLink() {
    const other = language === 'fr' ? 'en' : 'fr';
    const query = new URLSearchParams();
    if (category) query.set('category', category);
    if (group) query.set('preset', preset);
    if (topic) query.set('topic', topicId);
    if (brand && [...preferredBrand.list.options].some(opt => opt.value === brand)) query.set('brand', brand);
    link.lang = link.hreflang = other;
    link.href = base(other) + (query.size ? '?' + query : '');
  }

  let autoReference = Boolean(group || topic);
  let autoGrade = Boolean(group);
  let autoPack = Boolean(topic?.pack);
  if (autoGrade) viscosity.value = group.grades[preset];
  if (autoPack) {
    const choice = [...packaging.options].find(opt => opt.dataset.pack === topic.pack);
    if (choice) choice.selected = true;
  }
  if (group || topic || (brand && category)) form.querySelector('.inquiry-specs').open = true;
  function refresh() {
    if (autoReference) productReference.value = group ? group.names[language] : topic[language].reference;
    intro.textContent = topic ? topic[language].hint : translations[language].inquiryDescription;
    syncLink();
  }
  productReference.addEventListener('input', () => { autoReference = false; });
  viscosity.addEventListener('input', () => { autoGrade = false; });
  packaging.addEventListener('change', () => { autoPack = false; });
  preferredBrand.addEventListener('input', () => { brand = ''; syncLink(); });
  function clearSuggestions() {
    if (autoReference) productReference.value = '';
    if (autoGrade) viscosity.value = '';
    if (autoPack) packaging.selectedIndex = 0;
    autoReference = autoGrade = autoPack = false;
    group = topic = null;
    refresh();
  }
  interest.addEventListener('change', () => {
    category = interest.value;
    clearSuggestions();
    history.replaceState(null, '', base(language) + link.search);
  });
  form.addEventListener('reset', () => {
    category = brand = '';
    clearSuggestions();
    history.replaceState(null, '', base(language));
  });
  refresh();
  enableDraftSwitch(link, refresh, () => false);
}

if (form) {
  // Keep the list shortcut on the blank form, away from prefilled requests.
  const startList = form.querySelector('[data-list-start]');
  startList.hidden = ['item', 'preset', 'brand', 'category'].some(key => pageParameters.has(key));
  form.addEventListener('reset', () => { startList.hidden = false; });
  form.addEventListener('invalid', event => {
    const input = event.target;
    if (!input.value.trim()) input.setCustomValidity(translations[language].requiredField);
    else if (input.type === 'email' && (input.validity.typeMismatch || input.validity.patternMismatch)) input.setCustomValidity(translations[language].invalidEmail);
  }, true);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (requestInFlight) return;
    for (const input of form.querySelectorAll('input[required], textarea[required]')) {
      if (!input.value.trim()) { input.setCustomValidity(translations[language].requiredField); input.reportValidity(); return; }
    }
    inquiryText = formatInquiry();
    preview.textContent = inquiryText;
    form.hidden = true;
    result.hidden = false;
    window.duneQuote?.paint();
    status.textContent = '';
    result.scrollIntoView({ block: 'start' });
    try {
      prepareInquiryRequest();
      void submitInquiry();
    } catch {
      inquiryPhase = 'error';
      inquiryError = 'service_unavailable';
      updateInquiryState();
    }
  });
  form.querySelectorAll('input, textarea, select').forEach(input => input.addEventListener('input', () => input.setCustomValidity('')));
  sendInquiryButton.addEventListener('click', () => { void submitInquiry(); });
  document.querySelector('#edit-inquiry').addEventListener('click', () => {
    if (requestInFlight) return;
    if (inquiryPhase === 'accepted') {
      form.reset();
      activeRequest = null;
      activeRequestSignature = '';
    }
    inquiryPhase = 'idle';
    inquiryError = '';
    result.hidden = true;
    form.hidden = false;
    window.duneQuote?.paint();
    form.elements.name.focus();
  });
  document.querySelector('#copy-inquiry').addEventListener('click', async () => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(inquiryText);
      status.textContent = translations[language].copySuccess;
    } catch { status.textContent = translations[language].copyFailure; }
  });
  document.querySelector('#download-inquiry').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob(['\uFEFF' + inquiryText], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'DUNE-business-inquiry.txt';
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}
const year = document.querySelector('#year');
if (year) year.textContent = String(new Date().getFullYear());
setLanguage(language);
if (form) {
  if (pageParameters.has('items') || pageParameters.has('item')) {
    if (pageParameters.has('items')) initQuoteList();
    else initProductEnquiry();
    // A new enquiry after a successful submission starts from a blank form.
    form.addEventListener('reset', () => initOrdinaryEnquiry(new URLSearchParams()), { once: true });
  } else {
    initOrdinaryEnquiry(pageParameters);
  }
}
window.duneQuote?.paint();
redirectLegacyRoute();
