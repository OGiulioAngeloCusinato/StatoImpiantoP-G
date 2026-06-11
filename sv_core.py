'''
@file L:/test/PyLogic/core.py

@date on 23 mag 2019
	
@author: Stefano Selmin <s.selmin@orion-srl.it>

@copyright: 2019 Orion S.r.l. - http://www.orion-srl.it/ All rights reserved.

This is UNPUBLISHED PROPRIETARY SOURCE CODE of Orion S.r.l.;
the contents of this file may not be disclosed to third parties, copied
or duplicated in any form, in whole or in part, without the prior
written permission of Orion S.r.l.
'''


from ctypes import cdll, c_char_p, c_int, c_float
import os
dir_path = os.path.dirname(os.path.realpath(__file__))
libpath = os.path.join(dir_path, 'dsr.dll')


class SharedVariables(object):

    def __init__(self, lib):
        self.typelist = ['double', 'bool', 'int']
        self.dllpath = lib
        self.mydll = cdll.LoadLibrary(self.dllpath)
        self.vars = {}
        self.mydll.Read_double.restype = c_float
        self.mydll.Read_bool.restype = c_int
        self.mydll.Read_int.restype = c_int

    def close(self):
        self.mydll.Close()

    def add(self, tag, tipo):
        tagb = c_char_p(bytes(tag, 'utf-8'))
        if tipo in self.typelist:
            if tag not in self.vars:
                self.mydll.Open(tagb)
                self.vars[tag] = tipo

    def read(self, tag, tipo='double'):
        res = None
        tagb = c_char_p(bytes(tag, 'utf-8'))
        if tag not in self.vars:
            self.add(tag, tipo)
        tipo = self.vars[tag]
        if tipo == 'int':
            res = self.mydll.Read_int(tagb)
        elif tipo == 'bool':
            res = self.mydll.Read_bool(tagb)
            if res == 1:
                res = True
            else:
                res = False
        else:
            res = self.mydll.Read_double(tagb)
        return res

    def write(self, tag, val, tipo='double'):
        tagb = c_char_p(bytes(tag, 'utf-8'))
        if tag not in self.vars:
            self.add(tag, tipo)
        tipo = self.vars[tag]
        res = None
        if tipo == 'int':
            res = self.mydll.Write_int(tagb, c_int(val))
        elif tipo == 'bool':
            if val == True:
                val = 1
            else:
                val = 0
            res = self.mydll.Write_bool(tagb, c_int(val))
        else:
            res = self.mydll.Write_double(tagb, c_float(val))
        return res


SVS = SharedVariables(libpath)


class SV(object):

    def __init__(self, var, tipo):
        self.tag = var
        SVS.add(var, tipo)
        self._v = None

    def write(self, val):
        self._v = round(val, 6)
        SVS.write(self.tag, val)

    def read(self):
        self._v = round(SVS.read(self.tag), 6)
        return self._v

    @property
    def v(self):
        return self.read()

    @v.setter
    def v(self, val):
        self.write(val)

    def __str__(self):
        return self.v
