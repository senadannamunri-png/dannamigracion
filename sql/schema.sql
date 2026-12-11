-- schema.sql — Modelo relacional de CowFarm en Tercera Forma Normal (3FN)
-- Ejecutar en phpMyAdmin (pestaña SQL) o con: mysql -u root < sql/schema.sql

CREATE DATABASE IF NOT EXISTS cowfarm_datos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cowfarm_datos;

DROP TABLE IF EXISTS pedidos;
DROP TABLE IF EXISTS productos;
DROP TABLE IF EXISTS vendedores;
DROP TABLE IF EXISTS compradores;
DROP TABLE IF EXISTS distribuidores;

CREATE TABLE vendedores (
    id_vendedor   VARCHAR(10)  PRIMARY KEY,
    nombre_finca  VARCHAR(100) NOT NULL,
    departamento  VARCHAR(60)  NOT NULL,
    municipio     VARCHAR(60)  NOT NULL,
    latitud       DECIMAL(9,6),
    longitud      DECIMAL(9,6),
    altitud_m     INT
);

CREATE TABLE productos (
    codigo_producto VARCHAR(10)  PRIMARY KEY,
    nombre_producto VARCHAR(100) NOT NULL,
    categoria       VARCHAR(50)  NOT NULL,
    unidad_medida   VARCHAR(20)  NOT NULL
);

CREATE TABLE compradores (
    id_comprador     VARCHAR(10)  PRIMARY KEY,
    tipo_comprador   VARCHAR(50)  NOT NULL,
    ciudad_comprador VARCHAR(60)  NOT NULL,
    correo_comprador VARCHAR(120) NOT NULL
);

CREATE TABLE distribuidores (
    id_distribuidor VARCHAR(10) PRIMARY KEY
);

CREATE TABLE pedidos (
    id_registro            VARCHAR(12)  PRIMARY KEY,
    uuid_transaccion       CHAR(36)     NOT NULL UNIQUE,
    codigo_pedido          VARCHAR(20)  NOT NULL,
    id_vendedor            VARCHAR(10)  NOT NULL,
    codigo_producto        VARCHAR(10)  NOT NULL,
    id_comprador           VARCHAR(10)  NOT NULL,
    id_distribuidor        VARCHAR(10)  NOT NULL,
    fecha_pedido           DATE         NOT NULL,
    cantidad               INT          NOT NULL CHECK (cantidad > 0),
    precio_unitario_cop    DECIMAL(12,2) NOT NULL,
    costo_produccion_cop   DECIMAL(12,2) NOT NULL,
    subtotal_cop           DECIMAL(14,2) NOT NULL,
    descuento_pct          TINYINT      NOT NULL CHECK (descuento_pct BETWEEN 0 AND 100),
    impuesto_pct           TINYINT      NOT NULL,
    costo_envio_cop        DECIMAL(12,2) NOT NULL,
    total_cop              DECIMAL(14,2) NOT NULL,
    metodo_pago            VARCHAR(30)  NOT NULL,
    estado_pago            VARCHAR(20)  NOT NULL,
    estado_pedido          VARCHAR(20)  NOT NULL,
    canal_venta            VARCHAR(20)  NOT NULL,
    margen_pct             DECIMAL(6,2),
    CONSTRAINT fk_ped_vendedor    FOREIGN KEY (id_vendedor)     REFERENCES vendedores(id_vendedor),
    CONSTRAINT fk_ped_producto    FOREIGN KEY (codigo_producto) REFERENCES productos(codigo_producto),
    CONSTRAINT fk_ped_comprador   FOREIGN KEY (id_comprador)    REFERENCES compradores(id_comprador),
    CONSTRAINT fk_ped_distribuidor FOREIGN KEY (id_distribuidor) REFERENCES distribuidores(id_distribuidor)
);

CREATE INDEX idx_pedidos_fecha  ON pedidos(fecha_pedido);
CREATE INDEX idx_pedidos_estado ON pedidos(estado_pedido);
