// Genera el PDF del "Rep. Diario de Contraseña" de STOD (Quetzales: CPRO_Contrasenas02.rpt con
// CPRO_RepContrasenasPA; Dólares: CPRO_Contrasenas022.rpt con CPRO_RepContrasenasPA$), igual que el
// visor de reportes de STOD: datos del procedimiento (solo lectura) -> .rpt -> PDF.
// No escribe en STOD ni envía correos. La cadena de conexión llega por la variable STOD_CONN.
//
// Uso: GenerarReporteDiario.exe <Q|USD> <desde yyyy-MM-dd> <hasta yyyy-MM-dd> <Autorizador|0> <IdEmpresa> <Usuario> <ruta.rpt> <salida.pdf>
// Compilar: ver compilar.ps1 (necesita Crystal Reports for .NET Framework 4.0 instalado).
using System;
using System.Data;
using System.Data.SqlClient;
using System.Globalization;
using CrystalDecisions.CrystalReports.Engine;
using CrystalDecisions.Shared;

class GenerarReporteDiario
{
    // Solo STOD de pruebas y STOD de producción, los mismos en que ORBIT deja grabar (stod_escritura.py)
    static readonly string[] SERVIDORES_PERMITIDOS = { "SRV-DESAIT5", "SRV-STOD2022" };
    const string BASE_STOD = "STOD_SAPBONE";

    static int Main(string[] args)
    {
        if (args.Length != 8)
        {
            Console.Error.WriteLine("Uso: GenerarReporteDiario.exe <Q|USD> <desde yyyy-MM-dd> <hasta yyyy-MM-dd> <Autorizador|0> <IdEmpresa> <Usuario> <ruta.rpt> <salida.pdf>");
            return 2;
        }
        string procedimiento = args[0] == "Q" ? "CPRO_RepContrasenasPA" : args[0] == "USD" ? "CPRO_RepContrasenasPA$" : null;
        DateTime desde, hasta;
        int autorizador, empresa;
        if (procedimiento == null
            || !DateTime.TryParseExact(args[1], "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out desde)
            || !DateTime.TryParseExact(args[2], "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out hasta)
            || !int.TryParse(args[3], out autorizador) || !int.TryParse(args[4], out empresa))
        {
            Console.Error.WriteLine("Parámetros inválidos: moneda Q o USD, fechas yyyy-MM-dd, autorizador e IdEmpresa numéricos.");
            return 2;
        }
        string usuario = args[5], rutaRpt = args[6], salida = args[7];
        string conexion = Environment.GetEnvironmentVariable("STOD_CONN");
        if (string.IsNullOrEmpty(conexion))
        {
            Console.Error.WriteLine("Falta la variable STOD_CONN.");
            return 2;
        }

        try
        {
            DataTable datos = new DataTable("Datos");
            using (SqlConnection cnn = new SqlConnection(conexion))
            {
                cnn.Open();
                using (SqlCommand cmd = new SqlCommand("SELECT @@SERVERNAME, DB_NAME()", cnn))
                using (SqlDataReader r = cmd.ExecuteReader())
                {
                    r.Read();
                    if (Array.IndexOf(SERVIDORES_PERMITIDOS, r.GetString(0).ToUpperInvariant()) < 0
                        || !BASE_STOD.Equals(r.GetString(1), StringComparison.OrdinalIgnoreCase))
                    {
                        Console.Error.WriteLine("Bloqueado: no es STOD de pruebas ni de producción (" + r.GetString(0) + "/" + r.GetString(1) + ").");
                        return 3;
                    }
                }
                // Mismos parámetros que el visor de reportes de STOD; el procedimiento solo hace SELECT.
                // Se envuelve en una transacción que siempre se revierte.
                using (SqlTransaction tx = cnn.BeginTransaction())
                using (SqlCommand cmd = new SqlCommand(procedimiento, cnn, tx))
                {
                    cmd.CommandType = CommandType.StoredProcedure;
                    cmd.CommandTimeout = 120;
                    cmd.Parameters.AddWithValue("@FDESDE", desde);
                    cmd.Parameters.AddWithValue("@FHASTA", hasta);
                    cmd.Parameters.AddWithValue("@AUTORIZADOR", autorizador.ToString());
                    cmd.Parameters.AddWithValue("@IdEmpresa", empresa);
                    cmd.Parameters.AddWithValue("@Usuario", usuario);
                    new SqlDataAdapter(cmd).Fill(datos);
                    tx.Rollback();
                }
            }
            if (datos.Rows.Count == 0)
            {
                Console.Error.WriteLine("No hay contraseñas con esos filtros.");
                return 4;
            }

            using (ReportDocument reporte = new ReportDocument())
            {
                reporte.Load(rutaRpt);
                reporte.SetDataSource(datos);
                // El .rpt está hecho sobre el procedimiento: sus parámetros se llenan con los mismos valores
                foreach (ParameterFieldDefinition p in reporte.DataDefinition.ParameterFields)
                {
                    if (p.IsLinked() || !string.IsNullOrEmpty(p.ReportName)) continue;
                    string nombre = p.Name.TrimStart('@').ToUpperInvariant();
                    object valor = nombre == "FDESDE" ? (object)desde : nombre == "FHASTA" ? (object)hasta
                        : nombre == "AUTORIZADOR" ? (object)autorizador.ToString() : nombre == "IDEMPRESA" ? (object)empresa
                        : nombre == "USUARIO" ? (object)usuario : null;
                    if (valor != null) reporte.SetParameterValue(p.Name, valor);
                }
                reporte.ExportToDisk(ExportFormatType.PortableDocFormat, salida);
                reporte.Close();
            }
            Console.WriteLine("OK " + datos.Rows.Count + " linea(s) -> " + salida);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.GetType().Name + ": " + ex.Message);
            return 1;
        }
    }
}
