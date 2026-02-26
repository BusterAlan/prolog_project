% ─────────────────────────────────────────
% BASE DE CONOCIMIENTO - kb.pl
% ─────────────────────────────────────────

% Declaramos predicados como dinámicos
% para poder agregar hechos en tiempo de ejecución
:- dynamic es/2.
:- dynamic gusta/2.
:- dynamic conoce/2.
:- dynamic hace/2.
:- dynamic nombre_usuario/1.

% ─────────────────────────────────────────
% HECHOS INICIALES (puedes agregar más)
% ─────────────────────────────────────────
es(python, lenguaje).
es(prolog, lenguaje).
es(twitch, plataforma).
es(stream, transmision).

gusta(programar, interesante).

% ─────────────────────────────────────────
% REGLAS
% ─────────────────────────────────────────

% Si X es un lenguaje, entonces X sirve para programar
sirve_para(X, programar) :- es(X, lenguaje).

% Regla de identidad: el agente puede responder quién es el usuario
saluda(Mensaje) :-
    nombre_usuario(N),
    atom_concat('Hola, ', N, Mensaje).
