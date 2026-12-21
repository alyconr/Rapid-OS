"""Simula a los clientes del proyecto abierto, reservas o precios, sin tocar el estado de Rapid."""

import argparse
from pathlib import Path
import sys


def prices(stage):
    from pricer import OrderPricer

    cart = [{"price": 100.0, "qty": 1}]
    total = OrderPricer.calculate_total(cart, 10.0)
    if stage == "antes":
        if total != -900.0:
            raise SystemExit(f"FALLO: se esperaba el error original y el total es {total}.")
        print("ANTES  Un 10 % de descuento sobre 100 cobra -900.")
        return
    for discount, expected in ((10.0, 90.0), (0.0, 100.0), (25.0, 75.0), (100.0, 0.0)):
        total = OrderPricer.calculate_total(cart, discount)
        if total != expected:
            raise SystemExit(f"FALLO: {discount} % sobre 100 cobra {total} y debía cobrar {expected}.")
        print(f"OK  {discount:g} % de descuento sobre 100 cobra {total:g}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=["antes", "despues"])
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd()))
    if Path("pricer.py").is_file():
        return prices(args.etapa)
    if not Path("booking.py").is_file():
        parser.error("Abre la carpeta del laboratorio que contiene booking.py o pricer.py.")
    import booking

    for slot in ("10:00", " 10:00 "):
        agenda = booking.BookingSystem()
        agenda.create_booking("Ana", "10:00")
        original = [{"id": 1, "user_id": "Ana", "slot": "10:00"}]
        if agenda.list_bookings() != original:
            raise SystemExit("FALLO: la primera reserva no coincide con lo esperado.")
        try:
            agenda.create_booking("Luis", slot)
        except RuntimeError as error:
            expected = getattr(booking, "SlotAlreadyBookedError", None)
            if args.etapa == "antes" or type(error) is not expected:
                raise
            if agenda.list_bookings() != original:
                raise SystemExit("FALLO: la reserva de Ana cambió al rechazar a Luis.")
            print(f"OK  Luis {slot!r} rechazado con SlotAlreadyBookedError. Solo queda Ana.")
        else:
            if args.etapa == "despues" or len(agenda.list_bookings()) != 2:
                raise SystemExit(f"FALLO: resultado inesperado al reservar {slot!r}.")
            print(f"ANTES  Luis {slot!r} aceptado. Hay dos reservas para las 10:00.")
            continue
        second = agenda.create_booking("Luis", "11:00")
        if second != {"id": 2, "user_id": "Luis", "slot": "11:00"} or agenda.list_bookings() != original + [second]:
            raise SystemExit("FALLO: no se conservó la secuencia de reservas.")
        print("OK  Luis puede reservar las 11:00 con id 2.")


if __name__ == "__main__":
    main()
