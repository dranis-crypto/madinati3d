extends RefCounted
## Sample data for the demo screenshots and tests (not used by the game).

static func mechanic(met_all := false, licence := false, duty := false) -> Dictionary:
	return {
		"id": "mechanic", "title": "ميكانيكي", "glyph": &"tools", "pay": "الراتب: 900 دج / 10 دقائق", "fee": 500,
		"has_licence": licence, "on_duty": duty,
		"requirements": [
			{"text": "بطاقة التعريف الوطنية", "met": true, "glyph": &"licence", "detail": "تُستخرج من دار المدينة"},
			{"text": "رخصة السياقة", "met": met_all, "glyph": &"car", "detail": "مدرسة تعليم السياقة"},
			{"text": "لست موظفاً في وظيفة أخرى", "met": true, "glyph": &"job"},
			{"text": "رصيد 500 دج لرسوم الرخصة", "met": met_all, "glyph": &"money"},
		],
	}

static func warehouse(licence := true, duty := true) -> Dictionary:
	return {
		"id": "warehouse", "title": "عامل مستودع", "glyph": &"job", "pay": "الراتب: 700 دج / 10 دقائق", "fee": 0,
		"has_licence": licence, "on_duty": duty,
		"requirements": [{"text": "بطاقة التعريف الوطنية", "met": true, "glyph": &"licence"}],
	}

static func listings() -> Array:
	return [
		{"id": "h101", "kind": "villa", "title": "", "district": "BROOKLYN", "price": 1250000, "area_m2": 320, "floors": 2, "garden": true},
		{"id": "h102", "kind": "flat", "title": "", "district": "MAYFAIR", "price": 450000, "area_m2": 95, "floors": 1, "garden": false},
		{"id": "h103", "kind": "mansion", "title": "قصر الحديقة", "district": "MONTMARTRE", "price": 4800000, "area_m2": 760, "floors": 3, "garden": true},
		{"id": "h104", "kind": "villa", "title": "", "district": "MAYFAIR", "price": 980000, "area_m2": 240, "floors": 2, "garden": true},
		{"id": "h105", "kind": "flat", "title": "", "district": "BROOKLYN", "price": 380000, "area_m2": 80, "floors": 1, "garden": false},
	]

static func owned() -> Array:
	return [
		{"id": "h104", "kind": "villa", "title": "", "district": "MAYFAIR", "distance_m": 1240.0},
		{"id": "h090", "kind": "villa", "title": "", "district": "SOHO", "distance_m": 3900.0},
		{"id": "h102", "kind": "flat", "title": "", "district": "MAYFAIR", "distance_m": 860.0},
	]
