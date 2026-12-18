# Prova Google Books

Chiave presente: si (39 caratteri)

## en - subject:fantasy inpublisher:"Tor Books"
HTTP 200
totalItems=8, restituiti=8
motivi: {"senza ISBN": 2, "ACCETTATO": 6}
- The Anvil of the World | editore: None | ebook: False | 2010
- The Lord of Castle Black | editore: Macmillan | ebook: False | 2004-04-19
- The Urth of the New Sun | editore: None | ebook: False | 1987-01-01
- Wheel of Stars | editore: Tom Doherty Assoc Llc | ebook: False | 1991-05-01

## it - subject:fantasy inpublisher:"Mondadori"
HTTP 200
totalItems=24, restituiti=20
motivi: {"lingua es": 3, "senza ISBN": 5, "ACCETTATO": 12}
- Mossflower | editore: Montena | ebook: False | 2004-11-01
- Il sentiero segreto | editore: None | ebook: False | 1984
- Peter Pan | editore: None | ebook: False | 1988
- Il meraviglioso mago di Oz | editore: Mondadori | ebook: False | 1978

## en - subject:fantasy
HTTP 200
totalItems=182, restituiti=20
motivi: {"isEbook=true": 1, "senza ISBN": 6, "ACCETTATO": 13}
- Winnie-the-Pooh | editore: None | ebook: True | 1926
- The City of Ember | editore: Random House Books for Young Readers | ebook: False | 2003
- Moominland Midwinter | editore: Macmillan | ebook: False | 2010-08-31
- The Talisman | editore: None | ebook: False | 1984

## it - romanzo fantasy
HTTP 200
totalItems=472, restituiti=20
motivi: {"ACCETTATO": 17, "isEbook=true": 1, "senza ISBN": 1, "senza autore": 1}
- Fantasy Lover | editore: None | ebook: False | 2009
- Dictatorshop | editore: Delos Digital srl | ebook: False | 2016-09-08
- Capitan Low | editore: Delos Digital srl | ebook: False | 2016-09-08
- Nelle nebbie del tempo | editore: Delos Digital srl | ebook: False | 2015-11-24

## Prova con la funzione vera dello script
en | subject:fantasy inpublisher:"Tor Books" -> libri accettati: 6 (con trama: 6)
it | subject:fantasy inpublisher:"Mondadori" -> libri accettati: 12 (con trama: 8)
it | subject:"Fantasy / Epic" -> libri accettati: 14 (con trama: 14)
