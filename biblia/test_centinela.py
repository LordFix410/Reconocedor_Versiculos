import unittest
from unittest.mock import patch
from biblia.centinela import Centinela
class Pruebas(unittest.TestCase):
 def setUp(self):
  self.t=100.; self.p=patch('biblia.centinela.time.monotonic',side_effect=lambda:self.t); self.p.start(); self.addCleanup(self.p.stop); self.c=Centinela()
 def parcial(self,t): return self.c.procesar_parcial(t)
 def test_rapido_y_no_repetir(self):
  self.assertIsNone(self.parcial('juan tres')); self.assertEqual(self.parcial('juan tres dieciseis')['versiculo'],16)
  self.assertIsNone(self.parcial('juan tres dieciseis porque dios amo')); self.assertIsNone(self.c.procesar('juan tres dieciseis porque dios amo')); self.t+=60; self.assertIsNone(self.c.procesar('juan tres dieciseis'))
 def test_pausa(self):
  self.parcial('juan tres'); self.t+=.7; self.assertEqual(self.c.tick()['tipo'],'CAPITULO'); self.assertEqual(self.parcial('juan tres dieciseis')['versiculo'],16)
 def test_compuesto(self):
  self.assertIsNone(self.parcial('salmos treinta treinta')); self.assertIsNone(self.parcial('salmos treinta treinta y')); self.assertEqual(self.parcial('salmos treinta treinta y cinco')['versiculo'],35)
 def test_correccion(self):
  self.parcial('juan tres dieciseis'); self.assertEqual(self.parcial('juan tres dieciseis perdon diecisiete')['versiculo'],17)
 def test_limites(self):
  self.assertIsNone(self.c.procesar('juan 22 1')); self.assertIsNone(self.c.procesar('salmos cero'))
 def test_digitos(self): self.assertEqual(self.c.procesar('juan 3:16')['versiculo'],16)
 def test_judas(self): self.assertEqual(self.c.procesar('judas versiculo cinco')['versiculo'],5)
 def test_contexto(self):
  self.c.procesar('juan tres dieciseis'); self.assertEqual(self.c.procesar('versiculo diecisiete')['versiculo'],17)
if __name__=='__main__': unittest.main()
